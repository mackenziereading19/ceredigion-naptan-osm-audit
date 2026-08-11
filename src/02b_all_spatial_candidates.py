#!/usr/bin/env python3

"""
Stage 02b: retain every plausible OSM spatial candidate within 250 m
for each Stage-01 unmatched active NaPTAN bus record.

This supplements Stage 02, which retained only the nearest OSM object.

No candidate relationship is automatically treated as a match.
"""

from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

NAPTAN_RAW = ROOT / "data/raw/naptan_523_raw.csv"
OSM_RAW = ROOT / "data/raw/osm_ceredigion_public_transport_raw.json"

UNMATCHED = (
    ROOT
    / "outputs/tables/01_active_naptan_without_exact_osm_atco.csv"
)

OUT = (
    ROOT
    / "outputs/tables/02b_all_spatial_candidates_within_250m.csv"
)

SUMMARY = (
    ROOT
    / "outputs/qa/02b_all_spatial_candidates_summary.txt"
)

EARTH_RADIUS_M = 6371008.8


def fail(message):
    raise SystemExit(f"ERROR: {message}")


def split_atco(value):
    if pd.isna(value):
        return []

    return [
        part.strip()
        for part in str(value).split(";")
        if part.strip()
    ]


def haversine_array(lat1, lon1, lat2, lon2):
    lat1 = np.radians(float(lat1))
    lon1 = np.radians(float(lon1))
    lat2 = np.radians(np.asarray(lat2, dtype=float))
    lon2 = np.radians(np.asarray(lon2, dtype=float))

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1)
        * np.cos(lat2)
        * np.sin(dlon / 2) ** 2
    )

    return (
        2
        * EARTH_RADIUS_M
        * np.arctan2(
            np.sqrt(a),
            np.sqrt(1 - a),
        )
    )


def flatten_osm():
    with OSM_RAW.open(encoding="utf-8") as f:
        payload = json.load(f)

    rows = []

    for element in payload.get("elements", []):
        tags = element.get("tags", {})

        if element.get("type") == "node":
            lat = element.get("lat")
            lon = element.get("lon")
        else:
            centre = element.get("center", {})
            lat = centre.get("lat")
            lon = centre.get("lon")

        if lat is None or lon is None:
            continue

        if not (
            tags.get("highway") == "bus_stop"
            or tags.get("public_transport") == "platform"
            or tags.get("amenity") == "bus_station"
        ):
            continue

        rows.append({
            "osm_type": element.get("type"),
            "osm_id": element.get("id"),
            "osm_lat": lat,
            "osm_lon": lon,
            "osm_name": tags.get("name"),
            "osm_name_en": tags.get("name:en"),
            "osm_name_cy": tags.get("name:cy"),
            "osm_highway": tags.get("highway"),
            "osm_public_transport": tags.get("public_transport"),
            "osm_amenity": tags.get("amenity"),
            "osm_atco_raw": tags.get("naptan:AtcoCode"),
            "osm_naptan_code": tags.get("naptan:NaptanCode"),
            "osm_naptan_common_name": tags.get("naptan:CommonName"),
            "osm_naptan_indicator": tags.get("naptan:Indicator"),
            "osm_naptan_bearing": tags.get("naptan:Bearing"),
            "osm_physically_present": tags.get("physically_present"),
        })

    df = pd.DataFrame(rows)

    if df.empty:
        fail("no OSM spatial candidates")

    df = df.drop_duplicates(
        subset=["osm_type", "osm_id"]
    ).copy()

    return df


def main():
    for path in [NAPTAN_RAW, OSM_RAW, UNMATCHED]:
        if not path.exists():
            fail(f"missing {path}")

    raw = pd.read_csv(
        NAPTAN_RAW,
        dtype={"ATCOCode": "string"},
    )

    unmatched = pd.read_csv(
        UNMATCHED,
        dtype={"ATCOCode": "string"},
    )

    wanted = [
        "ATCOCode",
        "NaptanCode",
        "CommonName",
        "ShortCommonName",
        "LocalityName",
        "Street",
        "Indicator",
        "Bearing",
        "StopType",
        "BusStopType",
        "Status",
        "Longitude",
        "Latitude",
    ]

    base = unmatched[["ATCOCode"]].merge(
        raw[wanted],
        on="ATCOCode",
        how="left",
        validate="one_to_one",
    )

    osm = flatten_osm()

    osm_lats = osm["osm_lat"].astype(float).to_numpy()
    osm_lons = osm["osm_lon"].astype(float).to_numpy()

    rows = []

    for _, stop in base.iterrows():
        distances = haversine_array(
            stop["Latitude"],
            stop["Longitude"],
            osm_lats,
            osm_lons,
        )

        indices = np.where(distances <= 250)[0]

        ordered = sorted(
            indices,
            key=lambda i: distances[i],
        )

        for rank, idx in enumerate(ordered, start=1):
            candidate = osm.iloc[idx]

            atco_values = split_atco(
                candidate["osm_atco_raw"]
            )

            if not atco_values:
                relation = "osm_no_atco"
            else:
                relation = "osm_different_atco"

            rows.append({
                "ATCOCode": stop["ATCOCode"],
                "NaptanCode": stop["NaptanCode"],
                "CommonName": stop["CommonName"],
                "ShortCommonName": stop["ShortCommonName"],
                "LocalityName": stop["LocalityName"],
                "Street": stop["Street"],
                "Indicator": stop["Indicator"],
                "Bearing": stop["Bearing"],
                "BusStopType": stop["BusStopType"],
                "naptan_lon": stop["Longitude"],
                "naptan_lat": stop["Latitude"],
                "candidate_rank": rank,
                "distance_m": float(distances[idx]),
                "candidate_relation": relation,
                "osm_type": candidate["osm_type"],
                "osm_id": candidate["osm_id"],
                "osm_name": candidate["osm_name"],
                "osm_name_en": candidate["osm_name_en"],
                "osm_name_cy": candidate["osm_name_cy"],
                "osm_highway": candidate["osm_highway"],
                "osm_public_transport":
                    candidate["osm_public_transport"],
                "osm_amenity": candidate["osm_amenity"],
                "osm_atco_raw": candidate["osm_atco_raw"],
                "osm_naptan_code":
                    candidate["osm_naptan_code"],
                "osm_naptan_common_name":
                    candidate["osm_naptan_common_name"],
                "osm_naptan_indicator":
                    candidate["osm_naptan_indicator"],
                "osm_naptan_bearing":
                    candidate["osm_naptan_bearing"],
                "osm_physically_present":
                    candidate["osm_physically_present"],
            })

    result = pd.DataFrame(rows)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)

    result.to_csv(OUT, index=False)

    candidate_counts = (
        result.groupby("ATCOCode")
        .size()
        if len(result)
        else pd.Series(dtype=int)
    )

    unmatched_with_candidates = candidate_counts.index.nunique()
    unmatched_without_candidates = (
        len(base) - unmatched_with_candidates
    )

    lines = [
        "CEREDIGION STAGE 02b — ALL SPATIAL CANDIDATES",
        "================================================",
        f"Stage 01 unmatched records: {len(base)}",
        f"Candidate relationships <=250m: {len(result)}",
        (
            "NaPTAN records with >=1 candidate: "
            f"{unmatched_with_candidates}"
        ),
        (
            "NaPTAN records with no candidate <=250m: "
            f"{unmatched_without_candidates}"
        ),
        "",
        "Candidate-count distribution per NaPTAN record:",
    ]

    if len(candidate_counts):
        distribution = (
            candidate_counts
            .value_counts()
            .sort_index()
        )

        for count, n_records in distribution.items():
            lines.append(
                f"{count} candidates: {n_records} NaPTAN records"
            )

    lines.extend([
        "",
        "Interpretation warning:",
        "This is a many-to-many candidate table.",
        "Candidate rank is based only on distance.",
        "The nearest OSM object is not automatically the correct one.",
    ])

    summary = "\n".join(lines)

    SUMMARY.write_text(
        summary + "\n",
        encoding="utf-8",
    )

    print(summary)

    print()
    print("=== NODDFA CANDIDATES ===")

    noddfa = result[
        result["ATCOCode"].isin([
            "5230CGX16522",
            "5230CGX16547",
        ])
    ]

    print(
        noddfa[
            [
                "ATCOCode",
                "Bearing",
                "candidate_rank",
                "distance_m",
                "osm_id",
                "osm_name",
                "osm_atco_raw",
            ]
        ].to_string(index=False)
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
