"""Run via Django shell in a read-only session. Only aggregated, whitelisted columns leave the archive."""

import csv
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, time, timedelta
from itertools import pairwise
from pathlib import Path

from django.db import connection

from admin_portal.operations.live_archive import read_original
from admin_portal.operations.models import LiveObservation as O
from admin_portal.operations.models import LivePublicationAudit as A

c = connection.cursor()
c.execute("show transaction_read_only")
if c.fetchone()[0] != "on":
    raise RuntimeError("Read-only session required")
obs = (
    O.objects.filter(cycle__reset_day__range=("2026-09-24", "2026-12-20"))
    .select_related("cycle")
    .order_by("cycle__reset_day")
)


def raw(o):
    return json.loads(
        read_original(
            Path(os.getenv("DATA_DIR", "/data")) / "live-originals",
            o.source,
            o.scope_key,
            o.original_sha256,
        )
    )["Response"]


def defs(t, cap=3, keys=None):
    c.execute(
        "select p.key,r.body from presence p join revision r on r.id=p.revision_id where p.locale='es' and p.type=%s and p.from_capture<=%s and (p.until_capture is null or p.until_capture>%s)"
        + (" and p.key=any(%s)" if keys is not None else ""),
        (f"Destiny{t}Definition", cap, cap)
        + ((list(map(str, keys)),) if keys is not None else ()),
    )
    return {int(h): json.loads(v) for h, v in c}


def name(v):
    return v.get("displayProperties", {}).get("name", "")


def table(filename, header):
    print("@@" + filename)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(header.split())
    return out.writerow


def joined(seq):
    return " ".join(map(str, sorted(set(seq))))


def clean(s):
    return " ".join(s.split())


def span(days):
    result = []
    for d in sorted(set(days)):
        if result and result[-1][1] + timedelta(days=1) == d:
            result[-1][1] = d
        else:
            result.append([d, d])
    return " ".join(str(a) if a == b else f"{a}/{b}" for a, b in result)


def signature(a):
    objectives = tuple(
        sorted(x["objective"]["objectiveHash"] for x in a.get("challenges", []))
    )
    rewards = tuple(
        sorted(
            (
                i["itemQuantity"]["itemHash"],
                i["itemQuantity"].get("quantity", 0),
                i["itemQuantity"].get("hasConditionalVisibility", False),
            )
            for r in a.get("visibleRewards", [])
            for i in r.get("rewardItems", [])
        )
    )
    return (
        a.get("isFocusedActivity"),
        a.get("isVisible"),
        a.get("canLead"),
        a.get("canJoin"),
        a.get("difficultyTier"),
        objectives,
        tuple(sorted(a.get("modifierHashes", []))),
        rewards,
    )


def subset(rows, index):
    return {h for h, r in rows.items() if index is None or r[index]}


def transitions(series):
    return sum(a != b for a, b in pairwise(series))


profiles = {}
history = defaultdict(dict)
milestones = defaultdict(dict)
counts = Counter()
reward_stats = Counter()
meta = {}
sizes = defaultdict(list)
past = Counter()
folder = Path(os.getenv("DATA_DIR", "/data")) / "live-originals"
enabled = defaultdict(Counter)
gates = defaultdict(Counter)
for rev in A.objects.filter(observation__in=obs).select_related("observation"):
    o = rev.observation
    old = json.loads(read_original(folder, o.source, o.scope_key, rev.original_sha256))[
        "Response"
    ]
    latest = raw(o)
    past[(o.source, "same" if old == latest else "different")] += 1
    if o.source == "profile":

        def selection(p):
            return {
                k: {x["activityHash"]: signature(x) for x in v["availableActivities"]}
                for k, v in p["characterActivities"]["data"].items()
            }

        past[
            (
                "profile",
                "signals_same"
                if selection(old) == selection(latest)
                else "signals_changed",
            )
        ] += 1
for o in obs.filter(status="published"):
    day = o.cycle.reset_day
    content = read_original(folder, o.source, o.scope_key, o.original_sha256)
    sizes[o.source].append(len(content))
    if o.source not in ("profile", "milestones"):
        continue
    p = json.loads(content)["Response"]
    if o.source == "milestones":
        for k, m in p.items():
            milestones[int(k)][day] = (o.manifest_capture_id, m)
        continue
    start = datetime.combine(day, time(17), UTC)
    origin = p.get("responseMintedTimestamp")
    minted = datetime.fromisoformat(origin) if origin else None
    if minted:
        delta = (minted - start).total_seconds()
        counts["mint_before_60s"] += int(delta < 60)
        counts["mint_before_5min"] += int(delta < 300)
    if not minted or not start <= minted < start + timedelta(days=1):
        counts["mint_outside"] += 1
    data = p["profile"]["data"]
    chars = p["characters"]["data"]
    byclass = {}
    for k, v in p["characterActivities"]["data"].items():
        cls = chars[k]["classType"]
        rows = {a["activityHash"]: signature(a) for a in v["availableActivities"]}
        assert len(rows) == len(v["availableActivities"])
        byclass[cls] = rows
        for act in v["availableActivities"]:
            for scope in ("leader", "fireteam"):
                for idx in act.get(scope + "RequirementFailureIndices", []):
                    gates[o.manifest_capture_id, act["activityHash"], scope][idx] += 1
            groups = act.get("visibleRewards", [])
            shape = tuple(sorted(g.get("displayBehavior", -1) for g in groups))
            reward_stats[(bool(act.get("isFocusedActivity")), shape)] += 1
        for h, s in rows.items():
            history[h].setdefault(day, {})[cls] = s
        for field in (
            "difficultyTierCollections",
            "selectableSkullCollections",
            "availableActivityInteractables",
        ):
            counts[field] += len(v.get(field, {}))
        for t in v.get("difficultyTierCollections", {}).values():
            for position, z in enumerate(t["difficultyTiers"]):
                enabled[
                    o.manifest_capture_id,
                    t["difficultyTierCollectionHash"],
                    position,
                    z["difficultyTierIndex"],
                ][z["isEnabled"]] += 1
                counts["tiers"] += 1
                counts["tiers_enabled"] += int(z["isEnabled"])
                counts["fixed"] += len(z.get("fixedActivitySkulls", []))
        for t in v.get("selectableSkullCollections", {}).values():
            for z in t["selectableSkulls"]:
                counts["selectable"] += 1
                counts["selectable_enabled"] += int(z["isEnabled"])
    assert set(byclass) == {0, 1, 2}
    profiles[day] = [byclass[i] for i in range(3)]
    meta[day] = (
        o.manifest_capture_id,
        data.get("currentSeasonHash"),
        data.get("activeEventCardHash"),
    )
caps = sorted({x[0] for x in meta.values()})
days = sorted(profiles)
hashes = set(history) | {
    a["activityHash"]
    for group in milestones.values()
    for _, m in group.values()
    for a in m.get("activities", [])
}
D = {cap: defs("Activity", cap, hashes) for cap in caps}
T = {cap: defs("ActivityType", cap) for cap in caps}
Dest = {cap: defs("Destination", cap) for cap in caps}
M = {cap: defs("Milestone", cap, milestones) for cap in caps}


def typ(h, d):
    cap = meta[d][0]
    return D[cap].get(h, {}).get("activityTypeHash", 0)


def title(h, d):
    cap = meta[d][0]
    return clean(name(D[cap].get(h, {})))


def category(t, cap):
    return clean(name(T[cap].get(t, {}))) or f"#{t}"


out = table(
    "jornadas",
    "dia manifest temporada tarjeta titan cazador hechicero union comunes foco altas bajas cambios_foco cambios_desafio cambios_mod cambios_recompensa salto",
)
prev = None
for d, l in profiles.items():
    u = set.union(*map(set, l))
    common = set.intersection(*map(set, l))
    focus = set.union(*(subset(v, 0) for v in l))
    for label, i in [
        ("available", None),
        ("focused", 0),
        ("visible", 1),
        ("lead", 2),
        ("join", 3),
        ("objectives", 5),
        ("mods", 6),
        ("rewards", 7),
    ]:
        counts["equal_" + label] += int(len({frozenset(subset(v, i)) for v in l}) == 1)
    changes = [""] * 7
    if prev:
        before = set.union(*map(set, profiles[prev]))
        changes = [len(u - before), len(before - u)]
        for i in (0, 5, 6, 7):
            changes.append(
                sum(
                    any(
                        history[h][prev][k][i] != history[h][d][k][i]
                        for k in history[h][prev].keys() & history[h][d].keys()
                    )
                    for h in u & before
                )
            )
        changes.append((d - prev).days)
    out([d, *meta[d], *map(len, l), len(u), len(common), len(focus), *changes])
    prev = d
out = table(
    "actividades",
    "tipo categoria hash nombre destino lugar modo aforo lista dificultad_def dias titan cazador hechicero tres visible lider unirse foco desafios modificadores recompensas niveles objetivos mods items fechas foco_fechas desafios_fechas cambios_obj cambios_mod cambios_rec variantes_manifest",
)
lookups = defaultdict(set)
for h, byday in sorted(history.items(), key=lambda z: (typ(z[0], max(z[1])), z[0])):
    last = max(byday)
    cap = meta[last][0]
    a = D[cap].get(h, {})
    t = typ(h, last)

    def dates(i, byday=byday):
        return [
            d for d, classes in byday.items() if any(s[i] for s in classes.values())
        ]

    values = [s for classes in byday.values() for s in classes.values()]
    objectives = {x for s in values for x in s[5]}
    mods = {x for s in values for x in s[6]}
    items = {x[0] for s in values for x in s[7]}
    for key, vals in [
        ("Objective", objectives),
        ("ActivityModifier", mods),
        ("InventoryItem", items),
    ]:
        lookups[key].update(vals)
    change = [
        sum(
            any(x[k][i] != y[k][i] for k in x.keys() & y.keys())
            for x, y in zip(list(byday.values()), list(byday.values())[1:])
        )
        for i in (5, 6, 7)
    ]
    variants = {(typ(h, d), title(h, d)) for d in byday}
    out(
        [
            t,
            category(t, cap),
            h,
            title(h, last),
            clean(name(Dest[cap].get(a.get("destinationHash"), {}))),
            a.get("placeHash"),
            a.get("directActivityModeType"),
            a.get("matchmaking", {}).get("maxPlayers"),
            len(a.get("playlistItems", [])),
            a.get("difficultyTierCollectionHash"),
            len(byday),
            *(sum(i in v for v in byday.values()) for i in range(3)),
            sum(len(v) == 3 for v in byday.values()),
            *(len(dates(i)) for i in (1, 2, 3, 0, 5, 6, 7)),
            joined(s[4] for s in values),
            joined(objectives),
            joined(mods),
            joined(items),
            span(byday),
            span(dates(0)),
            span(dates(5)),
            *change,
            len(variants),
        ]
    )
out = table(
    "tipos",
    "tipo categoria hashes dias minimo maximo conjuntos cambios disponibles_martes foco_hashes foco_min foco_max foco_conjuntos foco_cambios foco_martes foco_con_recompensa foco_sin_recompensa no_foco_con_recompensa no_foco_sin_recompensa",
)
for t in sorted({typ(h, d) for h, group in history.items() for d in group}):
    sets = []
    featured = []
    stats = Counter()
    for d in days:
        hs = {h for group in profiles[d] for h in group if typ(h, d) == t}
        fs = {h for h in hs if any(x[0] for x in history[h][d].values())}
        sets.append(frozenset(hs))
        featured.append(frozenset(fs))
        for h in hs:
            stats[(h in fs, any(s[7] for s in history[h][d].values()))] += 1

    def tues(seq):
        return sum(
            d.weekday() == 1 and a != b for d, a, b in zip(days[1:], seq, seq[1:])
        )

    out(
        [
            t,
            category(t, caps[-1]),
            len(set().union(*sets)),
            sum(map(bool, sets)),
            min(map(len, sets)),
            max(map(len, sets)),
            len(set(sets)),
            transitions(sets),
            tues(sets),
            len(set().union(*featured)),
            min(map(len, featured)),
            max(map(len, featured)),
            len(set(featured)),
            transitions(featured),
            tues(featured),
            *(stats[x, y] for x in (True, False) for y in (True, False)),
        ]
    )
out = table(
    "hitos",
    "hash nombre dias intervalos inicio_fin_distintos actividades objetivos modificadores fases",
)
for h, group in sorted(milestones.items()):
    activities = [a for _, m in group.values() for a in m.get("activities", [])]
    cap = group[max(group)][0]
    out(
        [
            h,
            clean(name(M[cap].get(h, {}))),
            len(group),
            span(group),
            len({(m.get("startDate"), m.get("endDate")) for _, m in group.values()}),
            joined(a["activityHash"] for a in activities),
            *(
                joined(x for a in activities for x in a.get(key, []))
                for key in ("challengeObjectiveHashes", "modifierHashes", "phaseHashes")
            ),
        ]
    )
out = table("referencias", "definicion hash manifest nombre")
for k, ids in lookups.items():
    for cap in caps:
        for h, v in sorted(defs(k, cap, ids).items()):
            out([k, h, cap, clean(name(v) or v.get("progressDescription", ""))])
out = table("muestra", "metrica valor")
for k, v in sorted(counts.items()):
    out([k, v])
for k, v in sorted(sizes.items()):
    out(["bytes_" + k, sum(v)])
for k, v in sorted(past.items()):
    out(["_".join(k), v])

out = table(
    "contrastes",
    "dia hito_mismos_desafios objetivos_publicos objetivos_perfil mismos_semanales hito_maestro evento_iron actividad_iron destacado_con_item_extra no_destacado_con_item_extra foco_tres_misiones",
)
for d in days:
    pub = [
        a
        for group in milestones.values()
        if d in group
        for a in group[d][1].get("activities", [])
    ]
    obj = {x for a in pub for x in a.get("challengeObjectiveHashes", [])}
    raids = {h for h, r in history.items() if d in r and typ(h, d) == 2043403989}
    per = {x for h in raids for s in history[h][d].values() for x in s[5]}
    master = [
        a["activityHash"] for a in pub if "Maestro" in title(a["activityHash"], d)
    ]
    extra = {
        h
        for h, r in history.items()
        if d in r and any(i[0] == 506612838 for s in r[d].values() for i in s[7])
    }
    focus = {h for h, s in profiles[d][0].items() if s[0]}
    out(
        [
            d,
            int(obj == per),
            joined(obj),
            joined(per),
            int(obj - {2620817143} == per - {2620817143, 372927999}),
            joined(master),
            int(meta[d][2] == 3319172235),
            int(2870733370 in profiles[d][0]),
            joined(extra & focus),
            joined(extra - focus),
            joined(h for h in focus if typ(h, d) == 556925641),
        ]
    )
out = table(
    "variantes",
    "manifest hash familia variante lugar destino modo_directo modos colecciones_seleccionables localizaciones requisitos descripcion",
)
for cap in caps:
    places = defs("Place", cap)
    modes = defs("ActivityMode", cap)
    for h, v in sorted(D[cap].items()):
        if h not in history or not any(meta[d][0] == cap for d in history[h]):
            continue
        out(
            [
                cap,
                h,
                clean(v.get("originalDisplayProperties", {}).get("name", "")),
                clean(v.get("selectionScreenDisplayProperties", {}).get("name", "")),
                clean(name(places.get(v.get("placeHash"), {}))),
                v.get("destinationHash"),
                clean(name(modes.get(v.get("directActivityModeHash"), {}))),
                joined(v.get("activityModeHashes", [])),
                joined(v.get("selectableSkullCollectionHashes", [])),
                len(v.get("activityLocationMappings", [])),
                len(v.get("requirements", [])),
                clean(v.get("displayProperties", {}).get("description", ""))[:150],
            ]
        )
out = table(
    "diferencias",
    "hash dias_comunes foco visible lider unirse tier objetivos mod recompensas",
)
for h, r in sorted(history.items()):
    common = [classes for classes in r.values() if len(classes) == 3]
    out(
        [
            h,
            len(common),
            *(
                sum(len({s[i] for s in group.values()}) > 1 for group in common)
                for i in range(8)
            ),
        ]
    )
out = table(
    "bonus",
    "hash dias_foco dias_fuera items_solo_foco items_solo_fuera mismos_items_con_y_sin_foco",
)
for h, r in sorted(history.items()):
    f = [s for v in r.values() for s in v.values() if s[0]]
    n = [s for v in r.values() for s in v.values() if not s[0]]
    if not f or not n:
        continue
    a = {i[0] for s in f for i in s[7]}
    b = {i[0] for s in n for i in s[7]}
    out(
        [
            h,
            sum(any(s[0] for s in v.values()) for v in r.values()),
            sum(not any(s[0] for s in v.values()) for v in r.values()),
            joined(a - b),
            joined(b - a),
            int(a == b),
        ]
    )

out = table(
    "portal",
    "manifest raiz categoria padre nodo nombre hijos hashes_definicion hashes_observados hashes_con_foco",
)
for cap in caps:
    graph = defs("FireteamFinderActivityGraph", cap)
    roots = next(iter(defs("GlobalConstants", cap).values()))[
        "portalActivityGraphRootNodesWithIcons"
    ]

    def walk(root, node, path, graph=graph, cap=cap):
        assert node not in path
        v = graph[node]
        direct = set(v.get("relatedActivityHashes", []))
        seen = {h for h in direct if any(meta[d][0] == cap for d in history.get(h, {}))}
        focus = {
            h
            for h in seen
            if any(
                meta[d][0] == cap and any(z[0] for z in group.values())
                for d, group in history[h].items()
            )
        }
        out(
            [
                cap,
                root,
                clean(name(graph[root])),
                path[-1] if path else "",
                node,
                clean(name(v)),
                len(v["children"]),
                joined(direct),
                joined(seen),
                joined(focus),
            ]
        )
        for child in v["children"]:
            walk(root, child, path + [node])

    for root in sorted(map(int, roots)):
        walk(root, root, [])
out = table("displays", "foco modos filas_personaje")
for (focus, shape), n in sorted(reward_stats.items()):
    out([int(focus), " ".join(map(str, shape)), n])
out = table(
    "dificultades",
    "manifest coleccion posicion indice_declarado nombre_por_posicion_no_verificado habilitada deshabilitada",
)
for cap in caps:
    tiers = defs("ActivityDifficultyTierCollection", cap)
    for (version, collection, position, idx), totals in sorted(enabled.items()):
        if version == cap:
            names = tiers[collection]["difficultyTiers"]
            out(
                [
                    cap,
                    collection,
                    position,
                    idx,
                    clean(name(names[position])) if position < len(names) else "",
                    totals[True],
                    totals[False],
                ]
            )
out = table("requisitos", "manifest actividad grupo indice texto incidencias")
for (cap, h, scope), indices in sorted(gates.items()):
    labels = D[cap][h].get("requirements", {}).get(scope + "RequirementLabels", [])
    for i, n in sorted(indices.items()):
        out(
            [
                cap,
                h,
                scope,
                i,
                clean(labels[i].get("displayString", ""))
                if 0 <= i < len(labels)
                else "",
                n,
            ]
        )
out = table("catalogo", "manifest tipo nombre definiciones sin_nombre observadas")
for cap in caps:
    c.execute(
        """select r.body->>'activityTypeHash',count(*),
              count(*) filter(where coalesce(r.body->'displayProperties'->>'name','')='')
              from presence p join revision r on r.id=p.revision_id where p.locale='es'
              and p.type='DestinyActivityDefinition' and p.from_capture<=%s
              and (p.until_capture is null or p.until_capture>%s) group by 1 order by 1""",
        (cap, cap),
    )
    for k, n, empty in c.fetchall():
        t = int(k or 0)
        observed = {
            h
            for h, group in history.items()
            if any(meta[d][0] == cap and typ(h, d) == t for d in group)
        }
        out([cap, t, category(t, cap), n, empty, len(observed)])
