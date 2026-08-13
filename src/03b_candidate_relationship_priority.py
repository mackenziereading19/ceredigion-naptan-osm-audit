#!/usr/bin/env python3

"""
Stage 03b: rank many-to-many NaPTAN–OSM candidate relationships.

Input
-----
outputs/tables/02b_all_spatial_candidates_within_250m.csv

Outputs
-------
outputs/tables/03b_candidate_relationship_priority.csv
outputs/tables/03b_naptan_candidate_summary.csv
outputs/qa/03b_candidate_relationship_priority_summary.txt

Important
---------
This stage ranks candidate relationships for human review.

The score is not a probability.
The highest-ranked OSM object is not automatically the correct match.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from pathlib import Path
import re
import sys
import unicodedata

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

INPUT = (
    ROOT
    / "outputs/tables/02b_all_spatial_candidates_within_250m.csv"
)

TABLE_DIR = ROOT / "outputs/tables"
QA_DIR = ROOT / "outputs/qa"


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def norm(value) -> str:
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


def text_similarity(a, b) -> float:
    a = norm(a)
    b = norm(b)

    if not a or not b:
        return 0.0

    return SequenceMatcher(
        None,
        a,
        b,
    ).ratio()


def best_name_similarity(row):
    naptan_values = [
        ("CommonName", row.get("CommonName")),
        ("ShortCommonName", row.get("ShortCommonName")),
    ]

    osm_values = [
        ("osm_name", row.get("osm_name")),
        ("osm_name_en", row.get("osm_name_en")),
        ("osm_name_cy", row.get("osm_name_cy")),
        (
            "osm_naptan_common_name",
            row.get("osm_naptan_common_name"),
        ),
    ]

    best = (0.0, "", "")

    for nf, nv in naptan_values:
        for of, ov in osm_values:
            score = text_similarity(nv, ov)

            if score > best[0]:
                best = (score, nf, of)

    return best


def distance_points(distance):
    d = float(distance)

    if d <= 10:
        return 4
    if d <= 25:
        return 3
    if d <= 50:
        return 2
    if d <= 100:
        return 1

    return 0


def name_points(score):
    if score >= 0.95:
        return 4
    if score >= 0.85:
        return 3
    if score >= 0.70:
        return 2
    if score >= 0.50:
        return 1

    return 0


def main() -> int:
    if not INPUT.exists():
        fail(f"missing {INPUT}")

    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        INPUT,
        dtype={
            "ATCOCode": "string",
            "NaptanCode": "string",
        },
    )

    if df.empty:
        fail("Stage 02b input is empty")

    name_results = df.apply(
        best_name_similarity,
        axis=1,
    )

    df["best_name_similarity"] = [
        item[0] for item in name_results
    ]

    df["best_naptan_name_field"] = [
        item[1] for item in name_results
    ]

    df["best_osm_name_field"] = [
        item[2] for item in name_results
    ]

    df["distance_points"] = (
        df["distance_m"]
        .map(distance_points)
    )

    df["name_points"] = (
        df["best_name_similarity"]
        .map(name_points)
    )

    df["relationship_score"] = (
        df["distance_points"]
        + df["name_points"]
    )

    df["osm_has_atco"] = (
        df["osm_atco_raw"].notna()
    )

    df["osm_has_name"] = (
        df[
            [
                "osm_name",
                "osm_name_en",
                "osm_name_cy",
                "osm_naptan_common_name",
            ]
        ]
        .notna()
        .any(axis=1)
    )

    df["same_name_exact_normalised"] = (
        df.apply(
            lambda row:
                bool(norm(row["CommonName"]))
                and norm(row["CommonName"]) == norm(row["osm_name"]),
            axis=1,
        )
    )

    candidate_counts = (
        df.groupby("ATCOCode")
        .size()
        .rename("candidate_count")
    )

    df = df.merge(
        candidate_counts,
        left_on="ATCOCode",
        right_index=True,
        how="left",
        validate="many_to_one",
    )

    df = df.sort_values(
        [
            "ATCOCode",
            "relationship_score",
            "distance_m",
            "best_name_similarity",
            "osm_id",
        ],
        ascending=[
            True,
            False,
            True,
            False,
            True,
        ],
    ).copy()

    df["relationship_rank"] = (
        df.groupby("ATCOCode")
        .cumcount()
        + 1
    )

    best = (
        df[df["relationship_rank"] == 1]
        .copy()
    )

    second = (
        df[df["relationship_rank"] == 2]
        [
            [
                "ATCOCode",
                "relationship_score",
                "distance_m",
                "best_name_similarity",
            ]
        ]
        .rename(
            columns={
                "relationship_score":
                    "second_relationship_score",
                "distance_m":
                    "second_distance_m",
                "best_name_similarity":
                    "second_name_similarity",
            }
        )
    )

    best = best.merge(
        second,
        on="ATCOCode",
        how="left",
        validate="one_to_one",
    )

    best["score_margin_over_second"] = (
        best["relationship_score"]
        - best["second_relationship_score"]
    )

    best["distance_margin_over_second_m"] = (
        best["second_distance_m"]
        - best["distance_m"]
    )

    def ambiguity(row):
        if row["candidate_count"] == 1:
            return "single_candidate"

        if pd.isna(row["second_relationship_score"]):
            return "single_candidate"

        if row["score_margin_over_second"] >= 3:
            return "clear_score_lead"

        if (
            row["score_margin_over_second"] >= 1
            and row["distance_margin_over_second_m"] >= 50
        ):
            return "moderate_lead"

        return "ambiguous_multiple_candidates"

    best["candidate_ambiguity"] = (
        best.apply(
            ambiguity,
            axis=1,
        )
    )

    df.to_csv(
        TABLE_DIR
        / "03b_candidate_relationship_priority.csv",
        index=False,
    )

    summary_cols = [
        "ATCOCode",
        "NaptanCode",
        "CommonName",
        "LocalityName",
        "Indicator",
        "Bearing",
        "candidate_count",
        "candidate_ambiguity",
        "osm_id",
        "osm_name",
        "distance_m",
        "relationship_score",
        "best_name_similarity",
        "osm_atco_raw",
        "second_relationship_score",
        "second_distance_m",
        "score_margin_over_second",
        "distance_margin_over_second_m",
    ]

    best[summary_cols].to_csv(
        TABLE_DIR
        / "03b_naptan_candidate_summary.csv",
        index=False,
    )

    ambiguity_counts = (
        best["candidate_ambiguity"]
        .value_counts()
    )

    lines = [
        "CEREDIGION STAGE 03b — MANY-TO-MANY REVIEW PRIORITY",
        "=====================================================",
        f"Candidate relationships: {len(df)}",
        f"NaPTAN records represented: {df['ATCOCode'].nunique()}",
        "",
        "Best-candidate ambiguity classes:",
    ]

    for label in [
        "single_candidate",
        "clear_score_lead",
        "moderate_lead",
        "ambiguous_multiple_candidates",
    ]:
        lines.append(
            f"{label}: "
            f"{int(ambiguity_counts.get(label, 0))}"
        )

    lines.extend(
        [
            "",
            "Relationship scoring:",
            "distance <=10m: 4 points",
            "distance 10-25m: 3",
            "distance 25-50m: 2",
            "distance 50-100m: 1",
            "distance 100-250m: 0",
            "",
            "name similarity >=0.95: 4 points",
            ">=0.85: 3",
            ">=0.70: 2",
            ">=0.50: 1",
            "<0.50: 0",
            "",
            "Ambiguity logic:",
            "single_candidate = exactly one OSM object <=250m",
            "clear_score_lead = best score leads second by >=3",
            "moderate_lead = best score leads by >=1 and is >=50m closer",
            "ambiguous_multiple_candidates = everything else",
            "",
            "Interpretation warning:",
            "The ambiguity label is a triage aid only.",
            "It does not establish correspondence.",
        ]
    )

    summary = "\n".join(lines)

    (
        QA_DIR
        / "03b_candidate_relationship_priority_summary.txt"
    ).write_text(
        summary + "\n",
        encoding="utf-8",
    )

    print(summary)

    print()
    print("=== NODDFA SUMMARY ===")

    noddfa = best[
        best["ATCOCode"].isin([
            "5230CGX16522",
            "5230CGX16547",
        ])
    ]

    print(
        noddfa[
            [
                "ATCOCode",
                "Bearing",
                "candidate_count",
                "candidate_ambiguity",
                "osm_id",
                "osm_name",
                "distance_m",
                "relationship_score",
                "second_distance_m",
                "second_relationship_score",
                "score_margin_over_second",
            ]
        ].to_string(index=False)
    )

    order = {
        "single_candidate": 0,
        "clear_score_lead": 1,
        "moderate_lead": 2,
        "ambiguous_multiple_candidates": 3,
    }

    display = best.copy()

    display["_ambiguity_order"] = (
        display["candidate_ambiguity"]
        .map(order)
    )

    display = display.sort_values(
        [
            "_ambiguity_order",
            "relationship_score",
            "distance_m",
        ],
        ascending=[
            True,
            False,
            True,
        ],
    )

    missing_link_queue = display[
        display["candidate_relation"].eq("osm_no_atco")
    ].copy()

    different_atco_queue = display[
        display["candidate_relation"].eq("osm_different_atco")
    ].copy()

    missing_link_export = missing_link_queue.drop(
        columns=["_ambiguity_order"],
        errors="ignore",
    )

    missing_link_export.to_csv(
        TABLE_DIR / "03b_missing_atco_review_queue.csv",
        index=False,
    )

    validation_register = (
        ROOT / "validation/manual_validation.csv"
    )

    if validation_register.exists():
        validated = pd.read_csv(
            validation_register,
            dtype={"ATCOCode": "string"},
        )

        validated_codes = set(
            validated["ATCOCode"]
            .dropna()
            .astype(str)
        )
    else:
        validated_codes = set()

    pending_missing = missing_link_export[
        ~missing_link_export["ATCOCode"].isin(validated_codes)
    ].copy()

    pending_missing.to_csv(
        TABLE_DIR / "03b_pending_missing_atco_review_queue.csv",
        index=False,
    )

    pending_different_atco = different_atco_queue[
        ~different_atco_queue["ATCOCode"].isin(validated_codes)
    ].copy()

    pending_different_atco.drop(
        columns=["_ambiguity_order"],
        errors="ignore",
    ).to_csv(
        TABLE_DIR / "03b_different_atco_review_queue.csv",
        index=False,
    )

    print()
    print(
        "Validated ATCO codes excluded from pending missing queue:",
        len(validated_codes),
    )
    print(
        "Pending missing-ATCO review records:",
        len(pending_missing),
    )

    print()
    print("=== TOP 20 PENDING MISSING-ATCO REVIEW TARGETS ===")

    print(
        pending_missing[
            [
                "ATCOCode",
                "CommonName",
                "LocalityName",
                "Bearing",
                "candidate_count",
                "candidate_ambiguity",
                "osm_id",
                "osm_name",
                "distance_m",
                "relationship_score",
                "best_name_similarity",
                "candidate_relation",
            ]
        ]
        .head(20)
        .to_string(index=False)
    )

    print()
    print("=== TOP 20 DIFFERENT-ATCO REVIEW TARGETS ===")

    print(
        different_atco_queue[
            [
                "ATCOCode",
                "CommonName",
                "LocalityName",
                "Bearing",
                "candidate_count",
                "candidate_ambiguity",
                "osm_id",
                "osm_name",
                "osm_atco_raw",
                "distance_m",
                "relationship_score",
                "best_name_similarity",
                "candidate_relation",
            ]
        ]
        .head(20)
        .to_string(index=False)
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
