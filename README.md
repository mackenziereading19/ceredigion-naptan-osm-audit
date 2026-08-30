# Ceredigion NaPTAN–OpenStreetMap Audit

A reproducible, evidence-bounded comparison of current NaPTAN public-transport
records for ATCO area 523 with relevant OpenStreetMap public-transport objects
in Ceredigion.

## Purpose

The project tests data correspondence and identifies cases requiring
investigation.

It does **not** assume that:

- NaPTAN is ground truth;
- OpenStreetMap is wrong whenever the datasets disagree;
- an automated match is sufficient evidence for an OSM edit;
- an unmatched NaPTAN record represents a missing physical stop.

The workflow separates:

1. automated discrepancy detection;
2. manual/evidential validation;
3. appropriate action.

## Audit status

The project progressed beyond its initial feasibility stage into manual and evidential validation of selected candidate relationships. The completed validation register is tracked at `validation/manual_validation.csv`.

The initial feasibility stage found a substantial structured discrepancy:

- 809 active NaPTAN bus records;
- 260 exact OSM `naptan:AtcoCode` matches;
- 549 active NaPTAN records without an exact ATCO match;
- 394 of those were more than 250 m from the initial OSM public-transport
  candidate population.

Boundary mismatch, NaPTAN record multiplicity, and omission of
`public_transport=stop_position` did not explain the large residual.

These figures are **not counts of confirmed missing OSM stops**.

See `docs/FEASIBILITY_FINDINGS.md` for the detailed feasibility evidence and `docs/MATCHING_AND_VALIDATION_METHOD.md` for the subsequent matching and validation methodology.

## Repository structure

- `src/` — reproducible analysis scripts
- `docs/` — methods and findings documentation
- `data/raw/` — local source snapshots, excluded from Git
- `data/interim/` — local intermediate datasets
- `data/processed/` — local processed datasets
- `outputs/` — generated QA and analytical outputs, excluded from Git
- `archive/feasibility/` — exploratory feasibility artefacts, excluded from Git

## Current workflow

The reproducible analysis pipeline consists of five executable stages:

1. `src/01_exact_linkage.py` — deterministic exact ATCO-code linkage;
2. `src/02_spatial_candidates.py` — nearest-candidate spatial diagnostic;
3. `src/02b_all_spatial_candidates.py` — many-to-many candidate generation
   within 250 m;
4. `src/03_review_priority.py` — exploratory nearest-candidate review
   prioritisation;
5. `src/03b_candidate_relationship_priority.py` — many-to-many relationship
   prioritisation used for final candidate review.

Stages 02b and 03b supersede the nearest-only Stage 02/03 approach for final
relationship review, but the earlier stages are retained as part of the
methodological audit trail.

Manual/evidential validation is recorded in
`validation/manual_validation.csv`.

No automated OSM editing is part of this repository.

## Reproducing the computational pipeline

The Python environment used for the audit is recorded in
`requirements-lock.txt`.

From the repository root, an equivalent environment can be created with:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
```

The core pipeline expects these local source snapshots:

```text
data/raw/naptan_523_raw.csv
data/raw/osm_ceredigion_public_transport_raw.json
```

The frozen historical source snapshots used for the completed audit remain
excluded from Git and are documented in `DATA_LICENSE.md`.

For independent current-data reruns, `src/00_acquire_current_inputs.py`
provides a machine-executable acquisition route for current NaPTAN area-523
records and relevant OpenStreetMap public-transport objects in Ceredigion.
Generated current inputs and their run-specific provenance manifest are written
beneath `data/current/` and excluded from Git.

This current-data workflow does not claim byte-for-byte reconstruction of the
historical snapshots and does not replace the evidence underlying the completed
manual validation. See `docs/CURRENT_DATA_RERUN.md` for the distinction and
tested rerun procedure.

With the required snapshots present, run from the repository root:

```bash
python src/01_exact_linkage.py
python src/02_spatial_candidates.py
python src/02b_all_spatial_candidates.py
python src/03_review_priority.py
python src/03b_candidate_relationship_priority.py
```

Generated analytical tables and QA summaries are written beneath `outputs/`
and are intentionally excluded from Git.

The completed manual validation register is tracked at:

```text
validation/manual_validation.csv
```

See `docs/MATCHING_AND_VALIDATION_METHOD.md` for the interpretation and
limitations of the matching and validation stages.

## Licensing, attribution and citation

Original software code in this repository is released under the MIT License.
This software licence does not apply to third-party source data or override
database rights associated with derived material.

The analysis uses NaPTAN public-transport information and OpenStreetMap data.

OpenStreetMap data is © OpenStreetMap contributors and is available under
the Open Database License (ODbL).

Raw source snapshots are not distributed through this repository. The exact
snapshots used for the completed audit are identified by hashes and
timestamps in [`DATA_LICENSE.md`](DATA_LICENSE.md), which also documents the
project's data-licensing and attribution boundaries.

The repository does not claim automated byte-for-byte reacquisition of the
exact historical raw snapshots. It does, however, provide a separate
machine-executable current-data acquisition route so the computational
methodology can be rerun against newly retrieved NaPTAN and OpenStreetMap
inputs. Historical audit reproduction and current-data reruns are therefore
documented as distinct reproducibility targets.

Citation metadata is provided in [`CITATION.cff`](CITATION.cff).
