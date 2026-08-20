# Data licensing, attribution and provenance

This repository contains original software and analytical documentation
alongside a tracked validation database derived from third-party datasets.

The MIT licence in `LICENSE` applies to the original software code. It does
not replace licences or rights applying to third-party data or database
material.

## NaPTAN

The analysis uses National Public Transport Access Nodes (NaPTAN) data for
ATCO area 523.

NaPTAN is published by the UK Department for Transport and is catalogued
under the UK Open Government Licence (OGL).

Required attribution for reuse of NaPTAN-derived public-sector information
should retain acknowledgement of the Department for Transport and the Open
Government Licence.

A suitable notice is:

    Contains public sector information licensed under the
    Open Government Licence v3.0.

The raw NaPTAN snapshot used for this completed audit is excluded from Git.

Local file:

    data/raw/naptan_523_raw.csv

SHA-256:

    e122aab6d7f5d69322884f1c5e854658a98274cb7002eeee54e42435debd21a2

Local file timestamp:

    2026-08-11 11:16:42 +0100

The repository does not currently contain a complete machine-executable
record of the acquisition route used to obtain this exact historical
snapshot. It therefore does not claim byte-for-byte independent
reacquisition of that file from a fresh clone.

NaPTAN dataset catalogue:
https://www.data.gov.uk/dataset/ff93ffc1-6656-47d8-9155-85ea0b8f2251/naptan

Open Government Licence v3.0:
https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/

## OpenStreetMap

OpenStreetMap data is © OpenStreetMap contributors and is available under
the Open Data Commons Open Database License (ODbL).

The audit used a local Overpass API extract with the following embedded
metadata:

    generator: Overpass API 0.7.62.11 87bfad18
    timestamp_osm_base: 2026-08-11T10:19:50Z
    timestamp_areas_base: 2026-08-10T18:13:11Z

Local file:

    data/raw/osm_ceredigion_public_transport_raw.json

SHA-256:

    609883d7c4fed4000de60b97d8f87da76976e93ae6f614dc0c260aab61a0aab1

The snapshot contains 375 retrieved OSM elements: 357 nodes and 18 ways.

The raw snapshot is excluded from Git.

OpenStreetMap copyright and attribution:
https://www.openstreetmap.org/copyright

Open Database License 1.0:
https://opendatacommons.org/licenses/odbl/1-0/

## Validation database

`validation/manual_validation.csv` is a derived analytical database.

It combines:

- NaPTAN identifiers, stop names and descriptive attributes;
- OpenStreetMap identifiers, names and related evidence where applicable;
- original analytical classifications, confidence assessments, evidence
  summaries and recommended actions produced during this audit.

The database must therefore not be interpreted as MIT-licensed merely
because the software code is distributed under MIT.

OpenStreetMap-derived database material remains subject to applicable ODbL
requirements. NaPTAN-derived information remains subject to the Open
Government Licence and its attribution requirements.

Where ODbL database rights apply to redistribution of this derived database,
the database is made available under ODbL 1.0, with the source notices above
retained.

Original analytical narrative and classifications authored for the audit are
not used to alter the licensing status of the underlying third-party source
data.

See `validation/README.md` for the attribution notice distributed alongside
the validation database.

## Generated outputs

Files beneath `outputs/` are generated locally and excluded from Git.

Their licensing requirements depend on which NaPTAN and OpenStreetMap source
fields they contain. They should not automatically be treated as MIT-
licensed software outputs.

## No OpenStreetMap edits

This repository documents an audit, not an automated OSM editing process.

No OpenStreetMap edits were performed as part of the completed audit.
Recommendations in the validation database remain evidence-bounded review
outcomes rather than instructions to modify OpenStreetMap.
