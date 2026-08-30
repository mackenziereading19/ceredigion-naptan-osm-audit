# Current-data acquisition and computational reruns

## Purpose

The completed Ceredigion NaPTAN–OpenStreetMap audit is based on frozen historical source snapshots documented in `DATA_LICENSE.md`.

Those historical inputs underpin the completed manual validation register and must not be silently replaced with newer data.

The repository also supports a separate current-data workflow. This allows the computational methodology to be rerun against newly acquired NaPTAN and OpenStreetMap data without changing the evidential basis of the completed historical audit.

## Acquisition

Run:

```bash
python src/00_acquire_current_inputs.py
```

The acquisition stage retrieves:

- the current national NaPTAN access-node CSV from the Department for Transport API and filters records whose ATCO code begins with `523`;
- current relevant OpenStreetMap public-transport objects within the Ceredigion administrative area through the Overpass API.

Generated files are written beneath:

```text
data/current/
```

This directory is excluded from Git.

Each acquisition also generates `acquisition_manifest.json`, containing retrieval timestamps, source endpoints, the Overpass query, record counts and SHA-256 hashes for the acquired files.

The manifest is run-specific provenance and is therefore generated locally rather than treated as a frozen repository artefact.

## Historical audit versus current rerun

These are deliberately separate concepts.

### Frozen historical audit

The historical source snapshots documented in `DATA_LICENSE.md` underpin the completed manual and evidential validation.

The validation register must be interpreted against those frozen inputs.

### Current-data rerun

`src/00_acquire_current_inputs.py` retrieves the current state of the source datasets.

A current rerun tests whether the computational methodology remains executable and structurally applicable to newly acquired data.

It does not reproduce the historical source snapshot byte-for-byte and does not update, invalidate or automatically extend the historical manual validation.

## Compatibility verification

On 30 August 2026, the current-data acquisition workflow was tested in an isolated environment created from the repository's locked Python requirements.

The acquired inputs contained:

- 909 NaPTAN area-523 records;
- 809 active NaPTAN bus records;
- 379 relevant OpenStreetMap objects.

All computational stages completed successfully:

1. deterministic exact ATCO linkage;
2. nearest-candidate spatial diagnostic;
3. many-to-many candidate generation;
4. original review-priority stage;
5. many-to-many relationship-priority stage.

The rerun produced:

- 260 exact active ATCO matches;
- 549 active NaPTAN records without an exact ATCO match;
- 155 non-exact records with at least one OSM candidate within 250 m;
- 394 non-exact records with no candidate within 250 m;
- 362 NaPTAN–OSM candidate relationships.

These values describe that current-data acquisition and should not be assumed to remain constant as NaPTAN or OpenStreetMap changes.

## Reproduction environment

Create the locked environment from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
```

Then acquire current inputs:

```bash
python src/00_acquire_current_inputs.py
```

The existing analysis stages currently expect the historical input filenames beneath `data/raw/`.

Current acquisition is intentionally kept separate rather than automatically overwriting those filenames. Any current-data computational rerun should use an isolated workspace or explicitly map the generated current inputs to the pipeline interface.

This separation prevents a current download from being mistaken for the frozen evidence underlying the completed audit.

## Interpretation boundary

Successful current-data execution establishes that the acquisition route and computational methodology remain compatible with the tested current inputs.

It does not establish that:

- the current datasets are identical to the historical snapshots;
- historical manual-validation decisions automatically apply to current data;
- a discrepancy represents an error in NaPTAN or OpenStreetMap;
- any OpenStreetMap edit is justified.

Manual and evidential validation remains a separate stage.
