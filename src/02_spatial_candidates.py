#!/usr/bin/env python3

"""
Stage 02: spatial candidate detection for active NaPTAN bus records
without an exact OSM ATCO-code match.

Inputs
------
data/raw/naptan_523_raw.csv
data/raw/osm_ceredigion_public_transport_raw.json
outputs/tables/01_active_naptan_without_exact_osm_atco.csv

Outputs
-------
outputs/tables/02_spatial_candidates.csv
outputs/tables/02_nearby_no_atco.csv
outputs/tables/02_nearby_different_atco.csv
outputs/tables/02_no_osm_within_250m.csv
outputs/qa/02_spatial_candidate_summary.txt

Important
---------
Distance produces candidate relationships only.

No spatial candidate is automatically treated as the same physical stop.
No discrepancy is automatically treated as an OSM error.
"""

from __future__ import annotations

from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

NAPTAN_RAW = ROOT / "data/raw/naptan_523_raw.csv"
OSM_RAW = ROOT / "data/raw/osm_ceredigion_public_transport_raw.json"

STAGE01_UNMATCHED = (
    ROOT
    / "outputs/tables/01_active_naptan_without_exact_osm_atco.csv"
)

TABLE_DIR = ROOT / "outputs/tables"
QA_DIR = ROOT / "outputs/qa"

EARTH_RADIUS_M = 6371008.8


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def split_atco(value) -> list[str]:
    if pd.isna(value):
        return []

    return [
        part.strip()
        for part in str(value).split(";")
        if part.strip()
    ]


def haversine_array(
    lat1: float,
    lon1: float,
    lat2: np.ndarray,
    lon2: np.ndarray,
) -> np.ndarray:
    lat1r = np.radians(float(lat1))
    lon1r = np.radians(float(lon1))

    lat2r = np.radians(lat2.astype(float))
    lon2r = np.radians(lon2.astype(float))

    dlat = lat2r - lat1r
    dlon = lon2r - lon1r

    a = (
        np.sin(dlat / 2.0) ** 2
        + np.cos(lat1r)
        * np.cos(lat2r)
        * np.sin(dlon / 2.0) ** 2
    )

    return (
        2.0
        * EARTH_RADIUS_M
        * np.arctan2(
            np.sqrt(a),
            np.sqrt(1.0 - a),
        )
    )


def flatten_osm() -> pd.DataFrame:
    if not OSM_RAW.exists():
        fail(f"missing {OSM_RAW}")

    with OSM_RAW.open(encoding="utf-8") as f:
        payload = json.load(f)

    rows = []

    for element in payload.get("elements", []):
        tags = element.get("tags", {})

        if element.get("type") == "node":
            lat = element.get("lat")
            lon = element.get("lon")
        else:
            center = element.get("center", {})
            lat = center.get("lat")
            lon = center.get("lon")

        rows.append(
            {
                "osm_type": element.get("type"),
                "osm_id": element.get("id"),
                "osm_lat": lat,
                "osm_lon": lon,
                "osm_highway": tags.get("highway"),
                "osm_public_transport": tags.get("public_transport"),
                "osm_amenity": tags.get("amenity"),
                "osm_name": tags.get("name"),
                "osm_name_en": tags.get("name:en"),
                "osm_name_cy": tags.get("name:cy"),
                "osm_atco_raw": tags.get("naptan:AtcoCode"),
                "osm_naptan_code": tags.get("naptan:NaptanCode"),
                "osm_naptan_common_name": tags.get("naptan:CommonName"),
                "osm_naptan_indicator": tags.get("naptan:Indicator"),
                "osm_naptan_bearing": tags.get("naptan:Bearing"),
            }
        )

    osm = pd.DataFrame(rows)

    if osm.empty:
        fail("OSM input contains no objects")

    # Candidate passenger-side public-transport representation.
    osm = osm[
        (
            osm["osm_highway"].eq("bus_stop")
            | osm["osm_public_transport"].eq("platform")
            | osm["osm_amenity"].eq("bus_station")
        )
        & osm["osm_lat"].notna()
        & osm["osm_lon"].notna()
    ].copy()

    if osm.empty:
        fail("No usable OSM spatial candidates remain")

    duplicate_identity = osm.duplicated(
        subset=["osm_type", "osm_id"],
        keep=False,
    )

    if duplicate_identity.any():
        fail(
            f"{int(duplicate_identity.sum())} OSM rows occur in "
            "duplicate object identities"
        )

    osm["osm_atco_codes"] = osm["osm_atco_raw"].map(split_atco)

    return osm


def main() -> int:
    for path in [NAPTAN_RAW, STAGE01_UNMATCHED]:
        if not path.exists():
            fail(f"missing {path}")

    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(
        NAPTAN_RAW,
        dtype={
            "ATCOCode": "string",
            "NaptanCode": "string",
        },
    )

    unmatched = pd.read_csv(
        STAGE01_UNMATCHED,
        dtype={
            "ATCOCode": "string",
            "NaptanCode": "string",
        },
    )

    # Restore useful NaPTAN attributes from canonical raw input
    # rather than relying on whatever Stage 01 happened to carry.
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
        "ModificationDateTime",
    ]

    missing = set(wanted) - set(raw.columns)

    if missing:
        fail(
            "NaPTAN raw input missing columns: "
            + ", ".join(sorted(missing))
        )

    base = unmatched[["ATCOCode"]].merge(
        raw[wanted],
        on="ATCOCode",
        how="left",
        validate="one_to_one",
    )

    if len(base) != len(unmatched):
        fail("NaPTAN enrichment changed Stage 01 row count")

    if base[["Longitude", "Latitude"]].isna().any().any():
        fail("Unmatched NaPTAN records contain missing coordinates")

    osm = flatten_osm()

    osm_lats = osm["osm_lat"].astype(float).to_numpy()
    osm_lons = osm["osm_lon"].astype(float).to_numpy()

    result_rows = []

    for _, stop in base.iterrows():
        distances = haversine_array(
            stop["Latitude"],
            stop["Longitude"],
            osm_lats,
            osm_lons,
        )

        nearest_order = np.argsort(distances)

        first_idx = int(nearest_order[0])
        nearest = osm.iloc[first_idx]
        nearest_distance = float(distances[first_idx])

        second_distance = (
            float(distances[int(nearest_order[1])])
            if len(nearest_order) > 1
            else np.nan
        )

        atco_codes = nearest["osm_atco_codes"]

        if nearest_distance <= 250:
            if len(atco_codes) == 0:
                candidate_class = "nearby_no_atco"
            else:
                candidate_class = "nearby_different_atco"
        else:
            candidate_class = "no_osm_within_250m"

        result_rows.append(
            {
                "ATCOCode": stop["ATCOCode"],
                "NaptanCode": stop["NaptanCode"],
                "CommonName": stop["CommonName"],
                "ShortCommonName": stop["ShortCommonName"],
                "LocalityName": stop["LocalityName"],
                "Street": stop["Street"],
                "Indicator": stop["Indicator"],
                "Bearing": stop["Bearing"],
                "StopType": stop["StopType"],
                "BusStopType": stop["BusStopType"],
                "Status": stop["Status"],
                "naptan_lon": stop["Longitude"],
                "naptan_lat": stop["Latitude"],
                "ModificationDateTime": stop["ModificationDateTime"],

                "nearest_osm_type": nearest["osm_type"],
                "nearest_osm_id": nearest["osm_id"],
                "nearest_osm_name": nearest["osm_name"],
                "nearest_osm_name_en": nearest["osm_name_en"],
                "nearest_osm_name_cy": nearest["osm_name_cy"],
                "nearest_osm_highway": nearest["osm_highway"],
                "nearest_osm_public_transport":
                    nearest["osm_public_transport"],
                "nearest_osm_amenity": nearest["osm_amenity"],
                "nearest_osm_atco_raw": nearest["osm_atco_raw"],
                "nearest_osm_naptan_code":
                    nearest["osm_naptan_code"],
                "nearest_osm_naptan_common_name":
                    nearest["osm_naptan_common_name"],
                "nearest_osm_naptan_indicator":
                    nearest["osm_naptan_indicator"],
                "nearest_osm_naptan_bearing":
                    nearest["osm_naptan_bearing"],
                "nearest_osm_lon": nearest["osm_lon"],
                "nearest_osm_lat": nearest["osm_lat"],

                "nearest_distance_m": nearest_distance,
                "second_nearest_distance_m": second_distance,
                "candidate_class": candidate_class,
            }
        )

    result = pd.DataFrame(result_rows)

    if len(result) != len(base):
        fail("Spatial stage changed row count")

    bins = [
        -np.inf,
        10,
        25,
        50,
        100,
        250,
        np.inf,
    ]

    labels = [
        "<=10m",
        "10-25m",
        "25-50m",
        "50-100m",
        "100-250m",
        ">250m",
    ]

    result["distance_band"] = pd.cut(
        result["nearest_distance_m"],
        bins=bins,
        labels=labels,
        right=True,
    )

    nearby_no_atco = result[
        result["candidate_class"].eq("nearby_no_atco")
    ].copy()

    nearby_different_atco = result[
        result["candidate_class"].eq("nearby_different_atco")
    ].copy()

    far = result[
        result["candidate_class"].eq("no_osm_within_250m")
    ].copy()

    result.to_csv(
        TABLE_DIR / "02_spatial_candidates.csv",
        index=False,
    )

    nearby_no_atco.to_csv(
        TABLE_DIR / "02_nearby_no_atco.csv",
        index=False,
    )

    nearby_different_atco.to_csv(
        TABLE_DIR / "02_nearby_different_atco.csv",
        index=False,
    )

    far.to_csv(
        TABLE_DIR / "02_no_osm_within_250m.csv",
        index=False,
    )

    distance_counts = (
        result["distance_band"]
        .value_counts()
        .reindex(labels)
        .fillna(0)
        .astype(int)
    )

    class_counts = (
        result["candidate_class"]
        .value_counts()
    )

    lines = [
        "CEREDIGION STAGE 02 — SPATIAL CANDIDATES",
        "==========================================",
        f"Stage 01 unmatched active NaPTAN records: {len(base)}",
        f"OSM spatial candidate objects: {len(osm)}",
        "",
        "Candidate classes:",
    ]

    for klass in [
        "nearby_no_atco",
        "nearby_different_atco",
        "no_osm_within_250m",
    ]:
        lines.append(
            f"{klass}: {int(class_counts.get(klass, 0))}"
        )

    lines.extend(
        [
            "",
            "Distance bands:",
        ]
    )

    for label in labels:
        lines.append(
            f"{label}: {int(distance_counts[label])}"
        )

    lines.extend(
        [
            "",
            "Distance statistics (metres):",
            result["nearest_distance_m"].describe().to_string(),
            "",
            "Interpretation warning:",
            "Spatial proximity identifies candidates only.",
            "nearby_different_atco is not automatically a conflicting",
            "identifier; it may represent legitimate paired boarding points.",
            "no_osm_within_250m is not automatically a confirmed missing stop.",
        ]
    )

    summary = "\n".join(lines)

    summary_path = QA_DIR / "02_spatial_candidate_summary.txt"
    summary_path.write_text(
        summary + "\n",
        encoding="utf-8",
    )

    print(summary)

    return 0


if __name__ == "__main__":
    sys.exit(main())
