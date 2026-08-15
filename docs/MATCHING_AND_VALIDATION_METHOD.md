# Matching and validation method

## Principle

A NaPTAN–OSM discrepancy is an investigation trigger, not proof that
either dataset is wrong.

The workflow separates:

1. identifier linkage;
2. spatial candidate generation;
3. relationship triage;
4. manual/evidential validation;
5. possible action.

No OSM edit should follow directly from automated matching.

## Stage 01 — exact identifier linkage

Stage 01 compares active NaPTAN bus records against OSM
`naptan:AtcoCode` values.

Compound semicolon-delimited OSM ATCO values are expanded before
comparison.

An unmatched ATCO code does not imply that the physical stop is absent
from OSM.

## Stage 02 — nearest-candidate diagnostic

The original Stage 02 retained only the nearest OSM public-transport
candidate.

This reproduced the feasibility spatial distribution but was later shown
to be insufficient for final review because paired or dense stop
environments may contain multiple plausible OSM objects.

## Stage 02b — many-to-many candidate generation

Stage 02b retains every relevant OSM candidate within 250 m of each
Stage-01 unmatched active NaPTAN record.

The current Ceredigion result is:

- 549 unmatched active NaPTAN records;
- 155 with at least one OSM candidate within 250 m;
- 394 with no OSM candidate within 250 m;
- 362 NaPTAN–OSM candidate relationships.

Only 73 of the 155 records have exactly one candidate.

This means nearest-neighbour matching is not sufficient as a general
correspondence method.

## Stage 03 — original review priority

Stage 03 ranked only the nearest OSM object for the `nearby_no_atco`
population.

It is retained as an exploratory predecessor but is superseded for
active review by Stage 03b.

The Noddfa case demonstrated why nearest-only review can hide relevant
second candidates.

## Stage 03b — relationship priority

Stage 03b operates on the many-to-many Stage-02b candidate table.

It scores candidate relationships using transparent distance and name
similarity rules.

The score is a triage device, not a probability.

Candidate relationships are separated into:

- `osm_no_atco`
- `osm_different_atco`

These must not be combined into one edit-oriented queue.

The New Inn Forge case demonstrated why this separation is necessary:
the nearest OSM object already carried the ATCO identifier for the
opposite/different NaPTAN boarding point.

## Completed manual validation universe

The final Stage-03b relationship universe contains 155 unique NaPTAN
ATCO records. All 155 have now been manually/evidentially reviewed and
are represented in the validation register.

The current relationship-validation state is therefore:

- 155 candidate-universe ATCO records;
- 155 of 155 manually/evidentially validated;
- zero candidate-universe ATCO records remain pending validation.

The full validation register contains 316 unique ATCO records because it
also preserves 161 earlier manual investigations that fall outside the
final 155-record Stage-03b relationship universe. These records are
retained as audit history and are not treated as part of the final
Stage-03b candidate universe.

The 394 Stage-02b records with no OSM candidate within 250 m remain
classified separately as `no_osm_within_250m`. They are not counted as
manually validated OSM relationships and are not treated as confirmed
missing OSM stops.

## Manual validation classifications observed so far

### verified_same_stop_missing_atco

Used where independent evidence strongly supports identity between the
NaPTAN boarding point and the OSM bus-stop/platform object, and the OSM
object lacks an ATCO identifier.

Examples:

- Old Mill Bakery
- Heol Gollen
- Heol Aberwennol

### verified_same_operational_stop_missing_atco

Used where the same operational stop is strongly supported but OSM
explicitly represents it as lacking permanent physical infrastructure.

Example:

- Tyn y fron Close

### ambiguous_stop_pair_geometry

Used where multiple NaPTAN and OSM stop objects exist but directional
correspondence cannot be resolved safely.

Example:

- Noddfa

### likely_directional_pair_existing_osm_atco

Used where the nearby OSM object already carries the identifier of
another plausible directional NaPTAN boarding point.

Example:

- New Inn Forge

### probable_same_service_geometry_discrepancy

Used where NaPTAN and OSM strongly appear to describe the same service
or facility but differ materially in boarding-point geometry.

Example:

- Cardigan Integrated Care Centre

## Action discipline

Automated output must never be treated as an edit instruction.

Possible outcomes after validation include:

- no action;
- OSM identifier addition;
- separate OSM stop-object investigation;
- geometry investigation;
- likely NaPTAN issue;
- unresolved case;
- discussion with OSM UK or relevant data authority.

Licensing and OSM editing/import policy must be checked before any
systematic edit activity.
