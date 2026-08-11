#!/usr/bin/env python3

"""
Stage 01: deterministic NaPTAN–OSM ATCO linkage.

Inputs
------
data/raw/naptan_523_raw.csv
data/raw/osm_ceredigion_public_transport_raw.json

Outputs
-------
outputs/tables/01_exact_active_matches.csv
outputs/tables/01_active_naptan_without_exact_osm_atco.csv
outputs/tables/01_osm_without_atco.csv
outputs/tables/01_osm_atco_not_in_area523.csv
outputs/tables/01_osm_matching_inactive_naptan.csv
outputs/qa/01_exact_linkage_summary.txt

This stage detects identifier correspondence only.

An unmatched identifier is not evidence that a physical stop is absent
from OpenStreetMap.
"""

from __future__ import annotations

from pathlib import Path
import json
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

NAPTAN_FILE = ROOT / "data/raw/naptan_523_raw.csv"
OSM_RAW_FILE = ROOT / "data/raw/osm_ceredigion_public_transport_raw.json"

TABLE_DIR = ROOT / "outputs/tables"
QA_DIR = ROOT / "outputs/qa"


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def split_atco(value) -> list[str]:
    """Split semicolon-delimited OSM ATCO values cautiously."""
    if pd.isna(value):
        return []

    return [
        part.strip()
        for part in str(value).split(";")
        if part.strip()
    ]


def load_naptan() -> pd.DataFrame:
    if not NAPTAN_FILE.exists():
        fail(f"missing {NAPTAN_FILE}")

    df = pd.read_csv(
        NAPTAN_FILE,
        dtype={
            "ATCOCode": "string",
            "NaptanCode": "string",
            "Status": "string",
            "StopType": "string",
        },
    )

    required = {
        "ATCOCode",
        "Status",
        "StopType",
        "Longitude",
        "Latitude",
    }

    missing = required - set(df.columns)

    if missing:
        fail(
            "NaPTAN input missing required columns: "
            + ", ".join(sorted(missing))
        )

    df["ATCO_norm"] = df["ATCOCode"].str.strip()

    if df["ATCO_norm"].isna().any():
        fail("NaPTAN contains null ATCOCode values")

    duplicate = df["ATCO_norm"].duplicated(keep=False)

    if duplicate.any():
        fail(
            f"NaPTAN contains {int(duplicate.sum())} rows "
            "in duplicated ATCOCode groups"
        )

    return df


def flatten_osm() -> pd.DataFrame:
    if not OSM_RAW_FILE.exists():
        fail(f"missing {OSM_RAW_FILE}")

    with OSM_RAW_FILE.open(encoding="utf-8") as f:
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
                "lat": lat,
                "lon": lon,
                "highway": tags.get("highway"),
                "public_transport": tags.get("public_transport"),
                "amenity": tags.get("amenity"),
                "name": tags.get("name"),
                "name_en": tags.get("name:en"),
                "name_cy": tags.get("name:cy"),
                "naptan_AtcoCode": tags.get("naptan:AtcoCode"),
                "naptan_NaptanCode": tags.get("naptan:NaptanCode"),
                "naptan_CommonName": tags.get("naptan:CommonName"),
                "naptan_Indicator": tags.get("naptan:Indicator"),
                "naptan_Street": tags.get("naptan:Street"),
                "naptan_Bearing": tags.get("naptan:Bearing"),
                "naptan_verified": tags.get("naptan:verified"),
                "all_tags_json": json.dumps(
                    tags,
                    ensure_ascii=False,
                    sort_keys=True,
                ),
            }
        )

    osm = pd.DataFrame(rows)

    if osm.empty:
        fail("OSM raw extract contains no elements")

    identity_duplicates = osm.duplicated(
        subset=["osm_type", "osm_id"],
        keep=False,
    )

    if identity_duplicates.any():
        fail(
            f"OSM extract contains {int(identity_duplicates.sum())} "
            "rows in duplicate object identities"
        )

    return osm


def expand_osm_atco(osm: pd.DataFrame) -> pd.DataFrame:
    rows = []

    for _, row in osm.iterrows():
        for code in split_atco(row["naptan_AtcoCode"]):
            record = row.to_dict()
            record["ATCO_norm"] = code
            rows.append(record)

    if not rows:
        return pd.DataFrame(
            columns=list(osm.columns) + ["ATCO_norm"]
        )

    expanded = pd.DataFrame(rows)

    duplicate_code = expanded["ATCO_norm"].duplicated(keep=False)

    if duplicate_code.any():
        duplicated = sorted(
            expanded.loc[duplicate_code, "ATCO_norm"]
            .dropna()
            .unique()
            .tolist()
        )

        fail(
            "OSM contains ATCO codes assigned to multiple objects: "
            + ", ".join(duplicated)
        )

    return expanded


def main() -> int:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    naptan = load_naptan()
    osm = flatten_osm()
    expanded = expand_osm_atco(osm)

    active_bus = naptan[
        naptan["Status"].str.lower().eq("active")
        & naptan["StopType"].isin(["BCT", "BCS"])
    ].copy()

    inactive_bus = naptan[
        naptan["Status"].str.lower().eq("inactive")
        & naptan["StopType"].isin(["BCT", "BCS"])
    ].copy()

    osm_codes = set(expanded["ATCO_norm"].dropna())
    all_naptan_codes = set(naptan["ATCO_norm"].dropna())

    active_match_mask = active_bus["ATCO_norm"].isin(osm_codes)

    exact = active_bus[
        active_match_mask
    ].merge(
        expanded,
        how="inner",
        on="ATCO_norm",
        suffixes=("_naptan", "_osm"),
        validate="one_to_one",
    )

    active_unmatched = active_bus[
        ~active_match_mask
    ].copy()

    osm_without_atco = osm[
        osm["naptan_AtcoCode"].isna()
    ].copy()

    osm_not_area523 = expanded[
        ~expanded["ATCO_norm"].isin(all_naptan_codes)
    ].copy()

    inactive_match = inactive_bus[
        inactive_bus["ATCO_norm"].isin(osm_codes)
    ].merge(
        expanded,
        how="inner",
        on="ATCO_norm",
        suffixes=("_naptan", "_osm"),
        validate="one_to_one",
    )

    exact.to_csv(
        TABLE_DIR / "01_exact_active_matches.csv",
        index=False,
    )

    active_unmatched.to_csv(
        TABLE_DIR / "01_active_naptan_without_exact_osm_atco.csv",
        index=False,
    )

    osm_without_atco.to_csv(
        TABLE_DIR / "01_osm_without_atco.csv",
        index=False,
    )

    osm_not_area523.to_csv(
        TABLE_DIR / "01_osm_atco_not_in_area523.csv",
        index=False,
    )

    inactive_match.to_csv(
        TABLE_DIR / "01_osm_matching_inactive_naptan.csv",
        index=False,
    )

    active_count = len(active_bus)
    exact_count = len(exact)
    unmatched_count = len(active_unmatched)

    match_rate = (
        exact_count / active_count * 100
        if active_count else 0
    )

    summary = "\n".join(
        [
            "CEREDIGION NAPTAN–OSM EXACT LINKAGE",
            "====================================",
            f"NaPTAN total records: {len(naptan)}",
            f"Active NaPTAN bus records: {active_count}",
            f"Inactive NaPTAN bus records: {len(inactive_bus)}",
            f"OSM retrieved objects: {len(osm)}",
            (
                "OSM objects with naptan:AtcoCode: "
                f"{int(osm['naptan_AtcoCode'].notna().sum())}"
            ),
            (
                "Expanded individual OSM ATCO codes: "
                f"{len(expanded)}"
            ),
            "",
            f"Exact active ATCO matches: {exact_count}",
            f"Active NaPTAN without exact ATCO match: {unmatched_count}",
            f"Exact match rate: {match_rate:.2f}%",
            "",
            (
                "OSM objects without naptan:AtcoCode: "
                f"{len(osm_without_atco)}"
            ),
            (
                "OSM ATCO codes absent from area-523 extract: "
                f"{len(osm_not_area523)}"
            ),
            (
                "Inactive NaPTAN bus records still ATCO-linked in OSM: "
                f"{len(inactive_match)}"
            ),
            "",
            "Interpretation warning:",
            "An absent exact ATCO match is not evidence that a physical",
            "stop is absent from OSM.",
        ]
    )

    summary_file = QA_DIR / "01_exact_linkage_summary.txt"
    summary_file.write_text(summary + "\n", encoding="utf-8")

    print(summary)
    print()
    print("Outputs written to:")
    print(TABLE_DIR)
    print(QA_DIR)

    return 0


if __name__ == "__main__":
    sys.exit(main())
