# Ceredigion NaPTAN–OpenStreetMap Audit
## Feasibility findings

Date of feasibility work: 2026-08-11

## Purpose

This feasibility stage tested whether there is a sufficiently substantial
NaPTAN–OpenStreetMap discrepancy in Ceredigion to justify a reproducible
public-transport data audit.

The exercise does not assume that NaPTAN is ground truth or that an OSM
difference is an OSM error.

A discrepancy is a candidate for investigation, not an automatic edit.

## Input populations

NaPTAN ATCO area 523:

- 909 total records
- 813 active records
- 96 inactive records
- 802 active BCT records
- 7 active BCS records
- 4 active RSE records
- 809 active bus comparison records (BCT + BCS)
- ATCOCode unique across all 909 records
- 905 non-null NaptanCode values, all unique

OSM Ceredigion public-transport extraction:

- 375 relevant objects in initial extraction
- 346 highway=bus_stop objects
- 273 objects carrying naptan:AtcoCode
- 102 retrieved objects without naptan:AtcoCode

## Exact ATCO linkage

Among 809 active NaPTAN bus records:

- 260 had an exact OSM ATCO-code match
- 549 did not
- exact active-NaPTAN to OSM ATCO match rate: 32.14%

Among 273 OSM objects carrying an ATCO code:

- 262 matched a record in the current area-523 NaPTAN extract
- 11 did not

Most of those 11 represented rail or other non-area-523 identifiers rather
than obvious stale bus-stop tags.

Two inactive NaPTAN bus records remained ATCO-tagged in OSM.

## Spatial diagnostic

For the 549 active NaPTAN bus records without an exact ATCO match:

- 12 had an OSM candidate within 10 m
- 38 were within 10–25 m
- 20 were within 25–50 m
- 35 were within 50–100 m
- 50 were within 100–250 m
- 394 were more than 250 m from the nearest retrieved OSM public-transport candidate

The median nearest-OSM distance for the 549 records was approximately
1.09 km.

## Geographic denominator check

OSM relation 77904 was used for the Ceredigion administrative boundary.

All 809 active area-523 bus records fell inside or on the Ceredigion
boundary.

Therefore:

- 0 active comparison records were excluded by county-boundary mismatch
- all 394 >250 m residual records remained inside Ceredigion

The large residual is therefore not explained by ATCO-area spillover beyond
the Ceredigion boundary.

## NaPTAN multiplicity

The 394 >250 m records were investigated for close NaPTAN neighbours.

At a 50 m connected-component threshold:

- 394 records formed 226 spatial components
- 66 components contained one record
- 154 contained two records
- 4 contained three records
- 2 contained four records

This must not be interpreted as 226 physical stops.

Of the 160 multi-record components:

- 146 had an identical CommonName
- 159 had more than one bearing
- 113 had more than one indicator

This strongly indicates that much of the multiplicity represents legitimate
directional boarding points or stop pairs rather than simple duplicate
records.

## Character of the >250 m residual

All 394 residual records were:

- StopType BCT
- Status active
- TimingStatus OTH

BusStopType:

- MKD: 252
- CUS: 138
- HAR: 4

Indicators and directional bearings were populated for almost all records
and generally resembled conventional roadside stopping points.

CreationDateTime=2000-01-01 was not treated as a true creation date because
it occurred in:

- 342/394 (86.80%) of the residual
- 802/909 (88.23%) of the complete area-523 extract

It is therefore not distinctive evidence of residual-record age or
obsolescence.

## public_transport=stop_position sensitivity

A second OSM extraction found:

- 14 public_transport=stop_position objects
- 11 with bus=yes
- 3 rail/train stop positions
- 0 carrying naptan:AtcoCode

Among the original 394 >250 m residual records:

- 0 had an explicit bus=yes stop_position within 250 m
- 0 had a broader non-rail stop_position within 250 m

Therefore omission of stop_position objects from the initial OSM candidate
population does not explain the residual.

## Language-field observation

All inspected explicit NaPTAN language fields were null in the area-523
extract, including CommonNameLang and ShortCommonNameLang.

Welsh-language or Welsh-derived text nevertheless occurs in ordinary text
fields.

ShortCommonName must not be assumed to be a Welsh translation field; most
differences from CommonName are abbreviations or shortened descriptions.

This remains a secondary investigation question rather than a demonstrated
NaPTAN error.

## Feasibility decision

Continue.

The discrepancy is too large and too structured to dismiss as ordinary
identifier noise, geographic-boundary mismatch, NaPTAN stop multiplicity,
or omission of OSM stop_position objects.

However, no count from the feasibility stage should be described as a count
of confirmed missing OSM stops.

In particular:

- 549 = active NaPTAN records lacking an exact OSM ATCO match
- 394 = those records >250 m from the initial OSM candidate population
- 226 = exploratory 50 m spatial components among those 394

None is a validated count of missing physical bus stops.

## Next methodological stage

Build a reproducible classification pipeline:

1. exact ATCO-code linkage
2. identifier parsing and QA
3. spatial candidate detection
4. name / locality / direction comparison
5. distinction between paired boarding points and potential duplicates
6. manual/evidential validation
7. classification of likely OSM issue, likely NaPTAN issue, legitimate
   schema difference, or unresolved case

No automated OSM editing should follow directly from discrepancy detection.
