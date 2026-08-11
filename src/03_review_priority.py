#!/usr/bin/env python3

"""
Stage 03: prioritise nearby OSM objects without naptan:AtcoCode
for manual/evidential review.

This is a triage stage, not an automatic matching stage.

Inputs
------
outputs/tables/02_nearby_no_atco.csv

Outputs
-------
outputs/tables/03_nearby_no_atco_review_priority.csv
outputs/tables/03_priority_high.csv
outputs/tables/03_priority_medium.csv
outputs/tables/03_priority_low.csv
outputs/qa/03_review_priority_summary.txt

The score is deliberately transparent and conservative.
A high review priority does NOT mean that the OSM object should
automatically receive the NaPTAN identifier.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from pathlib import Path
import re
import sys
import unicodedata

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "outputs/tables/02_nearby_no_atco.csv"
TABLE_DIR = ROOT / "outputs/tables"
QA_DIR = ROOT / "outputs/qa"


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def normalise_text(value) -> str:
    if pd.isna(value):
        return ""

    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(
        ch for ch in text
        if not unicodedata.combining(ch)
    )
    text = text.casefold()

    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text,
    )

    return " ".join(text.split())


def similarity(a, b) -> float:
    a = normalise_text(a)
    b = normalise_text(b)

    if not a or not b:
        return 0.0

    return SequenceMatcher(
        None,
        a,
        b,
    ).ratio()


def best_name_similarity(row) -> tuple[float, str, str]:
    naptan_names = [
        ("CommonName", row.get("CommonName")),
        ("ShortCommonName", row.get("ShortCommonName")),
    ]

    osm_names = [
        ("nearest_osm_name", row.get("nearest_osm_name")),
        ("nearest_osm_name_en", row.get("nearest_osm_name_en")),
        ("nearest_osm_name_cy", row.get("nearest_osm_name_cy")),
        (
            "nearest_osm_naptan_common_name",
            row.get("nearest_osm_naptan_common_name"),
        ),
    ]

    best_score = 0.0
    best_naptan_field = ""
    best_osm_field = ""

    for naptan_field, naptan_value in naptan_names:
        for osm_field, osm_value in osm_names:
            score = similarity(
                naptan_value,
                osm_value,
            )

            if score > best_score:
                best_score = score
                best_naptan_field = naptan_field
                best_osm_field = osm_field

    return (
        best_score,
        best_naptan_field,
        best_osm_field,
    )


def distance_points(distance: float) -> int:
    if distance <= 10:
        return 4
    if distance <= 25:
        return 3
    if distance <= 50:
        return 2
    if distance <= 100:
        return 1

    return 0


def name_points(score: float) -> int:
    if score >= 0.95:
        return 4
    if score >= 0.85:
        return 3
    if score >= 0.70:
        return 2
    if score >= 0.50:
        return 1

    return 0


def review_priority(score: int) -> str:
    if score >= 6:
        return "high"
    if score >= 3:
        return "medium"

    return "low"


def main() -> int:
    if not INPUT.exists():
        fail(f"missing {INPUT}")

    TABLE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    QA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    df = pd.read_csv(
        INPUT,
        dtype={
            "ATCOCode": "string",
            "NaptanCode": "string",
        },
    )

    if df.empty:
        fail("Stage 02 nearby_no_atco input is empty")

    required = {
        "ATCOCode",
        "CommonName",
        "ShortCommonName",
        "LocalityName",
        "Indicator",
        "Bearing",
        "nearest_osm_type",
        "nearest_osm_id",
        "nearest_osm_name",
        "nearest_osm_name_en",
        "nearest_osm_name_cy",
        "nearest_osm_naptan_code",
        "nearest_osm_naptan_common_name",
        "nearest_osm_naptan_indicator",
        "nearest_osm_naptan_bearing",
        "nearest_distance_m",
        "candidate_class",
    }

    missing = required - set(df.columns)

    if missing:
        fail(
            "Stage 02 input missing columns: "
            + ", ".join(sorted(missing))
        )

    if not df["candidate_class"].eq(
        "nearby_no_atco"
    ).all():
        fail(
            "Input contains records outside "
            "candidate_class=nearby_no_atco"
        )

    name_results = df.apply(
        best_name_similarity,
        axis=1,
    )

    df["best_name_similarity"] = [
        x[0] for x in name_results
    ]

    df["best_naptan_name_field"] = [
        x[1] for x in name_results
    ]

    df["best_osm_name_field"] = [
        x[2] for x in name_results
    ]

    df["distance_points"] = (
        df["nearest_distance_m"]
        .astype(float)
        .map(distance_points)
    )

    df["name_points"] = (
        df["best_name_similarity"]
        .map(name_points)
    )

    df["review_score"] = (
        df["distance_points"]
        + df["name_points"]
    )

    df["review_priority"] = (
        df["review_score"]
        .map(review_priority)
    )

    df["osm_has_name"] = (
        df[
            [
                "nearest_osm_name",
                "nearest_osm_name_en",
                "nearest_osm_name_cy",
                "nearest_osm_naptan_common_name",
            ]
        ]
        .notna()
        .any(axis=1)
    )

    df["osm_has_naptan_code_only"] = (
        df["nearest_osm_naptan_code"].notna()
    )

    df["osm_has_naptan_metadata"] = (
        df[
            [
                "nearest_osm_naptan_code",
                "nearest_osm_naptan_common_name",
                "nearest_osm_naptan_indicator",
                "nearest_osm_naptan_bearing",
            ]
        ]
        .notna()
        .any(axis=1)
    )

    df["bearing_agrees"] = (
        df["Bearing"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.casefold()
        .eq(
            df["nearest_osm_naptan_bearing"]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.casefold()
        )
        & df["Bearing"].notna()
        & df["nearest_osm_naptan_bearing"].notna()
    )

    df["indicator_agrees"] = (
        df["Indicator"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.casefold()
        .eq(
            df["nearest_osm_naptan_indicator"]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.casefold()
        )
        & df["Indicator"].notna()
        & df["nearest_osm_naptan_indicator"].notna()
    )

    df = df.sort_values(
        [
            "review_score",
            "nearest_distance_m",
            "best_name_similarity",
        ],
        ascending=[
            False,
            True,
            False,
        ],
    ).reset_index(drop=True)

    df["review_rank"] = range(
        1,
        len(df) + 1,
    )

    ordered = [
        "review_rank",
        "review_priority",
        "review_score",
        "distance_points",
        "name_points",
        "best_name_similarity",
        "best_naptan_name_field",
        "best_osm_name_field",
        "ATCOCode",
        "NaptanCode",
        "CommonName",
        "ShortCommonName",
        "LocalityName",
        "Street",
        "Indicator",
        "Bearing",
        "nearest_distance_m",
        "nearest_osm_type",
        "nearest_osm_id",
        "nearest_osm_name",
        "nearest_osm_name_en",
        "nearest_osm_name_cy",
        "nearest_osm_naptan_code",
        "nearest_osm_naptan_common_name",
        "nearest_osm_naptan_indicator",
        "nearest_osm_naptan_bearing",
        "osm_has_name",
        "osm_has_naptan_code_only",
        "osm_has_naptan_metadata",
        "bearing_agrees",
        "indicator_agrees",
    ]

    remaining = [
        c for c in df.columns
        if c not in ordered
    ]

    df = df[
        ordered + remaining
    ]

    high = df[
        df["review_priority"].eq("high")
    ].copy()

    medium = df[
        df["review_priority"].eq("medium")
    ].copy()

    low = df[
        df["review_priority"].eq("low")
    ].copy()

    df.to_csv(
        TABLE_DIR
        / "03_nearby_no_atco_review_priority.csv",
        index=False,
    )

    high.to_csv(
        TABLE_DIR / "03_priority_high.csv",
        index=False,
    )

    medium.to_csv(
        TABLE_DIR / "03_priority_medium.csv",
        index=False,
    )

    low.to_csv(
        TABLE_DIR / "03_priority_low.csv",
        index=False,
    )

    score_counts = (
        df["review_score"]
        .value_counts()
        .sort_index(ascending=False)
    )

    distance_bands = pd.cut(
        df["nearest_distance_m"],
        bins=[
            -float("inf"),
            10,
            25,
            50,
            100,
            250,
        ],
        labels=[
            "<=10m",
            "10-25m",
            "25-50m",
            "50-100m",
            "100-250m",
        ],
    )

    lines = [
        "CEREDIGION STAGE 03 — REVIEW PRIORITY",
        "======================================",
        (
            "Input nearby_no_atco candidates: "
            f"{len(df)}"
        ),
        "",
        "Review priority:",
        f"high: {len(high)}",
        f"medium: {len(medium)}",
        f"low: {len(low)}",
        "",
        "Review score distribution:",
    ]

    for score, count in score_counts.items():
        lines.append(
            f"{score}: {count}"
        )

    lines.extend(
        [
            "",
            "Distance bands:",
        ]
    )

    for label in [
        "<=10m",
        "10-25m",
        "25-50m",
        "50-100m",
        "100-250m",
    ]:
        lines.append(
            f"{label}: "
            f"{int((distance_bands == label).sum())}"
        )

    lines.extend(
        [
            "",
            (
                "OSM candidates with any usable name: "
                f"{int(df['osm_has_name'].sum())}"
            ),
            (
                "OSM candidates with naptan:NaptanCode "
                "but no naptan:AtcoCode: "
                f"{int(df['osm_has_naptan_code_only'].sum())}"
            ),
            (
                "OSM candidates with any retained NaPTAN metadata: "
                f"{int(df['osm_has_naptan_metadata'].sum())}"
            ),
            "",
            (
                "Exact retained naptan:Indicator agreement: "
                f"{int(df['indicator_agrees'].sum())}"
            ),
            (
                "Exact retained naptan:Bearing agreement: "
                f"{int(df['bearing_agrees'].sum())}"
            ),
            "",
            "Scoring:",
            "distance <=10m = 4 points",
            "distance 10-25m = 3",
            "distance 25-50m = 2",
            "distance 50-100m = 1",
            "distance 100-250m = 0",
            "",
            "best name similarity >=0.95 = 4 points",
            ">=0.85 = 3",
            ">=0.70 = 2",
            ">=0.50 = 1",
            "<0.50 = 0",
            "",
            "high priority = score >=6",
            "medium priority = score 3-5",
            "low priority = score 0-2",
            "",
            "Interpretation warning:",
            "Review priority is only a triage device.",
            "It is not a probability and not a match confidence score.",
            "No candidate should receive an ATCO code without",
            "manual/evidential validation.",
        ]
    )

    summary = "\n".join(lines)

    (
        QA_DIR
        / "03_review_priority_summary.txt"
    ).write_text(
        summary + "\n",
        encoding="utf-8",
    )

    print(summary)

    print()
    print("Top 20 review candidates:")
    print()

    display_cols = [
        "review_rank",
        "review_priority",
        "review_score",
        "ATCOCode",
        "CommonName",
        "LocalityName",
        "Indicator",
        "Bearing",
        "nearest_distance_m",
        "nearest_osm_id",
        "nearest_osm_name",
        "best_name_similarity",
        "nearest_osm_naptan_code",
    ]

    print(
        df[display_cols]
        .head(20)
        .to_string(index=False)
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
