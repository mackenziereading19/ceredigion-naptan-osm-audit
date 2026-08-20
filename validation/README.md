# Validation database

`manual_validation.csv` contains the completed manual/evidential validation
register for the Ceredigion NaPTAN–OpenStreetMap audit.

It contains 549 unique NaPTAN ATCO records: exactly the 549 active records
that did not have a deterministic exact OSM ATCO-code match in the audited
source snapshots.

## Attribution and licensing

This database contains information derived from both NaPTAN and
OpenStreetMap alongside original analytical classifications and evidence
summaries.

NaPTAN:
Contains public sector information licensed under the Open Government
Licence v3.0. Source: UK Department for Transport NaPTAN.

OpenStreetMap:
© OpenStreetMap contributors. OpenStreetMap data is available under the
Open Data Commons Open Database License (ODbL).

Where ODbL database rights apply to redistribution of this derived database,
the database is made available under ODbL 1.0.

See `../DATA_LICENSE.md` for source hashes, provenance information and the
full licensing boundary.

## Interpretation

A row in this database is an evidential audit outcome, not an automated
editing instruction.

In particular:

- an unmatched NaPTAN record does not prove that an OSM stop is missing;
- an OSM/NaPTAN discrepancy does not prove either source is erroneous;
- recommended actions require the evidence and licensing limitations
  recorded by the project to be respected.
