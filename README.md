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

## Current feasibility finding

The feasibility stage found a substantial structured discrepancy:

- 809 active NaPTAN bus records;
- 260 exact OSM `naptan:AtcoCode` matches;
- 549 active NaPTAN records without an exact ATCO match;
- 394 of those were more than 250 m from the initial OSM public-transport
  candidate population.

Boundary mismatch, NaPTAN record multiplicity, and omission of
`public_transport=stop_position` did not explain the large residual.

These figures are **not counts of confirmed missing OSM stops**.

See `docs/FEASIBILITY_FINDINGS.md` for the detailed evidence.

## Repository structure

- `src/` — reproducible analysis scripts
- `docs/` — methods and findings documentation
- `data/raw/` — local source snapshots, excluded from Git
- `data/interim/` — local intermediate datasets
- `data/processed/` — local processed datasets
- `outputs/` — generated QA and analytical outputs, excluded from Git
- `archive/feasibility/` — exploratory feasibility artefacts, excluded from Git

## Current workflow

The first reproducible stage performs deterministic exact ATCO linkage between
active NaPTAN bus records and the saved OSM extraction.

No automated OSM editing is part of this repository.
