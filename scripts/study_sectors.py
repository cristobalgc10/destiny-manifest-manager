"""Read-only search for any reference to world lost sectors in archived live originals.

Run via the Django shell in a read-only session, e.g.
  docker exec -i -e PGOPTIONS=-cdefault_transaction_read_only=on <portal> python manage.py shell --no-imports < scripts/study_sectors.py
Only aggregated hashes, names, counts and normalised JSON paths are printed.
Character and account identifiers never leave the archive: long numeric keys become "*".
"""

import csv
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

from django.db import connection

from admin_portal.operations.live_archive import read_original
from admin_portal.operations.models import LiveObservation as O

c = connection.cursor()
c.execute("show transaction_read_only")
if c.fetchone()[0] != "on":
    raise RuntimeError("Read-only session required")

FOLDER = Path(os.getenv("DATA_DIR", "/data")) / "live-originals"
LOST_SECTOR_TYPE = 103143560


def defs(kind, cap):
    c.execute(
        "select p.key,r.body from presence p join revision r on r.id=p.revision_id "
        "where p.locale='es' and p.type=%s and p.from_capture<=%s "
        "and (p.until_capture is null or p.until_capture>%s)",
        (f"Destiny{kind}Definition", cap, cap),
    )
    return {int(h): json.loads(v) for h, v in c}


def name(v):
    return " ".join(v.get("displayProperties", {}).get("name", "").split())


def table(filename, header):
    print("@@" + filename)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(header.split())
    return out.writerow


def norm(path):
    parts = []
    for p in path:
        if isinstance(p, int):
            parts.append("[]")
        elif p.isdigit() and len(p) >= 15:
            parts.append("*")
        elif p.isdigit():
            parts.append("#")
        else:
            parts.append(p)
    return ".".join(parts)


def walk(node, path, hit):
    if isinstance(node, dict):
        for k, v in node.items():
            if k.isdigit() and len(k) < 15:
                hit(int(k), path + [k], True)
            walk(v, path + [k], hit)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, path + [i], hit)
    elif isinstance(node, int) and not isinstance(node, bool):
        hit(node, path, False)
    elif isinstance(node, str) and node.isdecimal() and len(node) <= 10:
        hit(int(node), path, False)


published = list(
    O.objects.select_related("cycle")
    .filter(status="published", cycle__reset_day__range=("2026-09-24", "2026-12-20"))
    .order_by("cycle__reset_day")
)
caps = sorted({o.manifest_capture_id for o in published if o.manifest_capture_id})
A = {cap: defs("Activity", cap) for cap in caps}
I = {cap: defs("ActivityInteractable", cap) for cap in caps}
T = {cap: defs("ActivityType", cap) for cap in caps}

# Candidate hashes per Manifest: every lost-sector activity, every interactable pointing to one,
# their destinations' bubbles are documented separately in sectores-inventario.md.
candidates = {}
for cap in caps:
    sector = {
        h for h, v in A[cap].items() if v.get("activityTypeHash") == LOST_SECTOR_TYPE
    }
    inter = {
        h
        for h, v in I[cap].items()
        if any(e.get("activityHash") in sector for e in v.get("entries", []))
    }
    locations = {
        m["locationHash"]
        for h in sector
        for m in A[cap][h].get("activityLocationMappings", [])
    }
    nodes = {
        n["nodeId"]
        for g in defs("ActivityGraph", cap).values()
        for n in g["nodes"]
        if any(a.get("activityHash") in sector for a in n["activities"])
    }
    candidates[cap] = {
        "activity": sector,
        "interactable": inter,
        "location": locations,
        "node": nodes,
    }

out = table(
    "sector_catalogo",
    "manifest actividades_tipo_sector con_nombre interactuables_sector interactuables_total",
)
for cap in caps:
    s = candidates[cap]["activity"]
    out(
        [
            cap,
            len(s),
            sum(bool(name(A[cap][h])) for h in s),
            len(candidates[cap]["interactable"]),
            len(I[cap]),
        ]
    )

hits = defaultdict(Counter)  # (cap, kind, hash) -> Counter(source|path)
days_hit = defaultdict(set)
pairs = defaultdict(
    lambda: defaultdict(set)
)  # (cap, interactable, index) -> day -> classes
tiers = defaultdict(set)
skulls = defaultdict(set)
scanned = Counter()
for o in published:
    if o.source not in ("profile", "character_vendors", "milestones", "vendors"):
        continue
    cap = o.manifest_capture_id
    if cap not in candidates:
        continue
    day = o.cycle.reset_day
    body = json.loads(read_original(FOLDER, o.source, o.scope_key, o.original_sha256))[
        "Response"
    ]
    scanned[o.source] += 1
    lookup = {}
    for kind, values in candidates[cap].items():
        for h in values:
            lookup.setdefault(h, []).append(kind)

    def hit(value, path, as_key, o=o, cap=cap, day=day, lookup=lookup):
        for kind in lookup.get(value, ()):
            hits[(cap, kind, value)][
                o.source + " " + norm(path) + (" (clave)" if as_key else "")
            ] += 1
            days_hit[(cap, kind, value)].add(day)

    walk(body, [], hit)
    if o.source == "profile":
        chars = body["characters"]["data"]
        for cid, v in body["characterActivities"]["data"].items():
            cls = chars[cid]["classType"]
            for ref in v.get("availableActivityInteractables", []):
                pairs[
                    (
                        cap,
                        ref["activityInteractableHash"],
                        ref["activityInteractableElementIndex"],
                    )
                ][day].add(cls)
            for k in v.get("difficultyTierCollections", {}):
                tiers[cap].add(int(k))
            for k in v.get("selectableSkullCollections", {}):
                skulls[cap].add(int(k))

out = table("sector_muestra", "metrica valor")
for k, v in sorted(scanned.items()):
    out(["observaciones_" + k, v])
for cap in caps:
    for kind, ids in candidates[cap].items():
        out([f"manifest_{cap}_{kind}", len(ids)])
    out([f"manifest_{cap}_colecciones_dificultad_perfil", len(tiers[cap])])
    out([f"manifest_{cap}_colecciones_calaveras_perfil", len(skulls[cap])])
    sector_tiers = {
        A[cap][h].get("difficultyTierCollectionHash")
        for h in candidates[cap]["activity"]
    } - {None}
    sector_skulls = {
        s
        for h in candidates[cap]["activity"]
        for s in A[cap][h].get("selectableSkullCollectionHashes", [])
    }
    out([f"manifest_{cap}_colecciones_dificultad_sector", len(sector_tiers)])
    out(
        [
            f"manifest_{cap}_colecciones_dificultad_sector_en_perfil",
            len(sector_tiers & tiers[cap]),
        ]
    )
    out([f"manifest_{cap}_colecciones_calaveras_sector", len(sector_skulls)])
    out(
        [
            f"manifest_{cap}_colecciones_calaveras_sector_en_perfil",
            len(sector_skulls & skulls[cap]),
        ]
    )

out = table("sector_referencias", "manifest tipo hash nombre dias ruta veces")
for (cap, kind, h), paths in sorted(hits.items()):
    label = name(A[cap].get(h, {})) if kind == "activity" else name(I[cap].get(h, {}))
    for p, n in paths.most_common():
        out([cap, kind, h, label, len(days_hit[(cap, kind, h)]), p, n])

out = table(
    "interactuables",
    "manifest interactuable indice actividad nombre tipo categoria destino dias clases primera ultima es_sector",
)
for (cap, ih, idx), byday in sorted(
    pairs.items(), key=lambda z: (z[0][0], str(z[0][1]), str(z[0][2]))
):
    entries = I[cap].get(ih, {}).get("entries", [])
    act = (
        entries[idx].get("activityHash")
        if isinstance(idx, int) and 0 <= idx < len(entries)
        else None
    )
    a = A[cap].get(act, {})
    t = a.get("activityTypeHash")
    classes = sorted({k for v in byday.values() for k in v})
    out(
        [
            cap,
            ih,
            idx,
            act,
            name(a),
            t,
            name(T[cap].get(t, {})),
            a.get("destinationHash"),
            len(byday),
            "".join(map(str, classes)),
            min(byday),
            max(byday),
            int(act in candidates[cap]["activity"]),
        ]
    )

out = table("interactuables_dia", "dia manifest pares conjunto particion trono")
by_day = defaultdict(set)
for (cap, ih, idx), byday in pairs.items():
    for d in byday:
        by_day[(d, cap)].add(f"{ih}:{idx}")
signatures = {}
for (d, cap), s in sorted(by_day.items()):
    key = frozenset(s)
    signatures.setdefault(key, len(signatures) + 1)
    partition = [int(p.split(":")[1]) for p in s if p.startswith("2913103485:")]
    assert len(partition) == 1
    entry = I[cap][2913103485]["entries"][partition[0]]
    out(
        [
            d,
            cap,
            len(s),
            signatures[key],
            entry["activityHash"],
            int("229191714:0" in s),
        ]
    )
