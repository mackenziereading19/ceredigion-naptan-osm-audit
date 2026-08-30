#!/usr/bin/env python3

from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import urllib.parse
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "current"

NAPTAN_URL = (
    "https://naptan.api.dft.gov.uk/v1/access-nodes"
    "?dataFormat=csv"
)

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

CEREDIGION_RELATION_ID = 77904
CEREDIGION_AREA_ID = 3600000000 + CEREDIGION_RELATION_ID

USER_AGENT = (
    "ceredigion-naptan-osm-audit/1.0 "
    "(current-input reproducibility acquisition)"
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()

    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)

    return h.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def download_naptan() -> dict:
    request = urllib.request.Request(
        NAPTAN_URL,
        headers={"User-Agent": USER_AGENT},
    )

    started = utc_now()

    with urllib.request.urlopen(request, timeout=180) as response:
        raw = response.read()

    finished = utc_now()

    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))

    if reader.fieldnames is None:
        raise RuntimeError("NaPTAN CSV has no header")

    required = {
        "ATCOCode",
        "Status",
        "StopType",
        "Longitude",
        "Latitude",
    }

    missing = required - set(reader.fieldnames)

    if missing:
        raise RuntimeError(
            "NaPTAN missing required columns: "
            + ", ".join(sorted(missing))
        )

    rows = list(reader)

    area_rows = [
        row
        for row in rows
        if (row.get("ATCOCode") or "").strip().startswith("523")
    ]

    output = OUT / "naptan_523_current.csv"

    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=reader.fieldnames,
        )
        writer.writeheader()
        writer.writerows(area_rows)

    active_bus = [
        row
        for row in area_rows
        if (row.get("Status") or "").strip().lower() == "active"
        and (row.get("StopType") or "").strip() in {"BCT", "BCS"}
    ]

    atco = [
        (row.get("ATCOCode") or "").strip()
        for row in area_rows
    ]

    duplicate_atco_rows = len(atco) - len(set(atco))

    return {
        "url": NAPTAN_URL,
        "started_utc": started,
        "finished_utc": finished,
        "output": str(output.relative_to(ROOT)),
        "sha256": sha256(output),
        "national_records": len(rows),
        "area523_records": len(area_rows),
        "active_bus_records": len(active_bus),
        "duplicate_atco_rows": duplicate_atco_rows,
    }


def download_osm() -> dict:
    query = f"""
[out:json][timeout:120];
area({CEREDIGION_AREA_ID})->.searchArea;
(
  nwr["highway"="bus_stop"](area.searchArea);
  nwr["public_transport"="platform"](area.searchArea);
  nwr["public_transport"="stop_position"](area.searchArea);
  nwr["amenity"="bus_station"](area.searchArea);
);
out center tags;
"""

    data = urllib.parse.urlencode(
        {"data": query}
    ).encode("utf-8")

    request = urllib.request.Request(
        OVERPASS_URL,
        data=data,
        headers={"User-Agent": USER_AGENT},
    )

    started = utc_now()

    with urllib.request.urlopen(request, timeout=180) as response:
        payload = json.load(response)

    finished = utc_now()

    elements = payload.get("elements", [])

    identities = {
        (element.get("type"), element.get("id"))
        for element in elements
    }

    if len(identities) != len(elements):
        raise RuntimeError(
            "Overpass result contains duplicate object identities"
        )

    output = OUT / "osm_ceredigion_public_transport_current.json"

    output.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    nodes = sum(
        element.get("type") == "node"
        for element in elements
    )

    ways = sum(
        element.get("type") == "way"
        for element in elements
    )

    relations = sum(
        element.get("type") == "relation"
        for element in elements
    )

    with_atco = sum(
        bool(
            (element.get("tags") or {}).get("naptan:AtcoCode")
        )
        for element in elements
    )

    return {
        "endpoint": OVERPASS_URL,
        "relation_id": CEREDIGION_RELATION_ID,
        "area_id": CEREDIGION_AREA_ID,
        "query": query.strip(),
        "started_utc": started,
        "finished_utc": finished,
        "output": str(output.relative_to(ROOT)),
        "sha256": sha256(output),
        "objects": len(elements),
        "nodes": nodes,
        "ways": ways,
        "relations": relations,
        "objects_with_atco": with_atco,
        "timestamp_osm_base": payload.get(
            "osm3s", {}
        ).get("timestamp_osm_base"),
        "copyright": payload.get(
            "osm3s", {}
        ).get("copyright"),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    naptan = download_naptan()
    osm = download_osm()

    manifest = {
        "purpose": (
            "Current-data acquisition for reproducible reruns. "
            "These files do not replace the frozen historical "
            "inputs used for the completed manual validation audit."
        ),
        "acquired_utc": utc_now(),
        "naptan": naptan,
        "openstreetmap": osm,
    }

    manifest_path = OUT / "acquisition_manifest.json"

    manifest_path.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("=== CURRENT INPUT ACQUISITION ===")
    print()
    print(
        f"NaPTAN area 523 records: "
        f"{naptan['area523_records']}"
    )
    print(
        f"NaPTAN active bus records: "
        f"{naptan['active_bus_records']}"
    )
    print(
        f"NaPTAN duplicate ATCO rows: "
        f"{naptan['duplicate_atco_rows']}"
    )
    print(
        f"NaPTAN SHA-256: "
        f"{naptan['sha256']}"
    )
    print()
    print(
        f"OSM objects: "
        f"{osm['objects']}"
    )
    print(
        f"OSM nodes: "
        f"{osm['nodes']}"
    )
    print(
        f"OSM ways: "
        f"{osm['ways']}"
    )
    print(
        f"OSM relations: "
        f"{osm['relations']}"
    )
    print(
        f"OSM objects with ATCO: "
        f"{osm['objects_with_atco']}"
    )
    print(
        f"OSM SHA-256: "
        f"{osm['sha256']}"
    )
    print()
    print(f"Manifest: {manifest_path}")
    print()
    print("CURRENT_INPUT_ACQUISITION=PASS")
    print("HISTORICAL_INPUTS_REPLACED=NO")


if __name__ == "__main__":
    main()
