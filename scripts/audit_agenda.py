"""Audit archived Destiny 2 signals via manage.py shell without contacting Bungie."""
import json
import os
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

START = date(2026, 9, 24)
TARGET = date(2026, 12, 22)
XUR = "2190858386"
TRIALS = 2723561970
IRON = 2870733370
# Standard hashes first. The other variants share the same rotating challenge.
RAIDS = (
    (1042180643,), (2381413764, 2918919505), (910380154,), (107319834, 1507509200),
    (3881495763, 3022541210), (1541433876, 4129614942), (1441982566, 3889634515),
    (2122313384,), (1374392663, 3257594522),
)
DUNGEONS = (
    (2032534090,), (313828469, 2716998124), (2582501063,), (2004855007, 2534833093),
    (1077850348,), (300092127, 4293676253), (4078656646, 1112917203),
    (3834447244, 3521648250), (2823159265, 3012587626), (1262462921, 2296818662),
)
PAIRS = ((0, 1), (2, 3), (4, 5), (6, 7), (0, 8), (2, 9), (4, 1), (6, 3), (5, 8), (7, 9))
PERMANENT = {1044919065, 3817322389, 2727361621}
WEEKLY = (2414366406, 2731120265, 3861074991, 2679233434, 1438876571,
          3866751775, 2855477577, 1784390328, 357861099)
DAILY = {2459426953, 2585014358, 3078484283, 1548376125, 2792232159,
         3814447687, 4288724222, 2773684844, 3918309429}
BANNER = (2570433546, 2684393063, 2454074184)
# Minimum observed across the 261 archived character vendor lists, diagnostic only.
MIN_VENDORS = 228


def expected(day):
    """Fixed hypotheses from before the December 22 reset, never used to fill gaps."""
    week = (day - date(2026, 9, 22)).days // 7
    banner = week % 4 == 0
    # Week 1 was Momentum Control (index 3). Skip each intervening Banner.
    weekly_index = (3 + week - 1 - week // 4) % len(WEEKLY)
    return {
        "raids": sorted(RAIDS[i % 9][0] for i in (2 * week, 2 * week + 1)),
        "dungeons": sorted(DUNGEONS[i][0] for i in PAIRS[(week - 1) % 10]),
        "weekly": [] if banner else [WEEKLY[weekly_index]],
        "iron": [BANNER[(week // 4) % 3]] if banner else [],
        "trials": not banner and day.weekday() in (4, 5, 6, 0),
        "xur": day.weekday() in (4, 5, 6, 0),
    }


def signals(activities, types):
    hashes = {a["activityHash"] for a in activities}
    challenges = {a["activityHash"] for a in activities if a.get("challenges")}
    focused = sorted(a["activityHash"] for a in activities if a.get("isFocusedActivity"))
    known = PERMANENT.union(*RAIDS, *DUNGEONS)
    unknown = {h for h in challenges - known if types[h] in (2043403989, 608898761)}
    known_pvp = DAILY.union(WEEKLY, BANNER, {IRON, TRIALS, 2546271325, 3959500077, 3986076500, 814159553})
    unknown.update(h for h in hashes - known_pvp if types[h] in (4088006058, 2371050408, 2112637710))
    return {
        "raids": sorted(group[0] for group in RAIDS if challenges.intersection(group)),
        "dungeons": sorted(group[0] for group in DUNGEONS if challenges.intersection(group)),
        "weekly": sorted(hashes.intersection(WEEKLY)),
        "iron": sorted(hashes.intersection(BANNER)),
        "control": IRON in hashes,
        "trials": TRIALS in hashes,
        "daily": sorted(hashes & DAILY),
        "portal": focused,
        "exotic": [h for h in focused if types[h] == 1227821118],
        "sectors": sorted(h for h in hashes if types[h] == 103143560),
        "unknown": sorted(unknown),
    }


def issues(day, row):
    errors = [key for key, value in expected(day).items() if row.get(key) != value]
    if row.get("control") != bool(row.get("iron")):
        errors.append("control")
    if len(row.get("daily", [])) != int(not row.get("trials")):
        errors.append("daily")
    if not row.get("portal") or len(row.get("exotic", [])) > 1 or row.get("unknown"):
        errors.append("profile")
    if row.get("xur") and not row.get("armor"):
        errors.append("inventory")
    return errors


def featured(visits):
    """One vote per visit. Never use later visits to rank a previous one."""
    last = {}
    permanent = None
    for day, armor in sorted(visits.items()):
        current = {item for item, _ in armor}
        permanent = current if permanent is None else permanent & current
        chosen = {}
        for item, cls in sorted(armor, key=lambda pair: last.get(pair[0], date.min)):
            if item not in permanent:
                chosen.setdefault(cls, item)
        yield day, list(chosen.values())
        last.update(dict.fromkeys(current, day))


def definitions(cursor, capture, table, keys):
    if not keys:
        return {}
    cursor.execute("""
        SELECT p.key, r.body FROM presence p JOIN revision r ON r.id=p.revision_id
        WHERE p.locale='es' AND p.type=%s AND p.key=ANY(%s) AND p.from_capture<=%s
        AND (p.until_capture IS NULL OR p.until_capture>%s)
    """, (table, list(map(str, keys)), capture, capture))
    return {int(key): json.loads(body) if isinstance(body, str) else body for key, body in cursor}


def original(obs):
    from admin_portal.operations.live_archive import read_original

    root = Path(os.getenv("DATA_DIR", "/data")) / "live-originals"
    return json.loads(read_original(root, obs.source, obs.scope_key, obs.original_sha256))["Response"]


def public_hash(value):
    if type(value) is not int or not 0 < value < 2**32:
        raise ValueError("invalid hash")
    return value


def profile_data(obs):
    payload = original(obs)
    classes = payload["characters"]["data"]
    lists = payload["characterActivities"]["data"]
    if len(lists) != 3 or {classes[k]["classType"] for k in lists} != {0, 1, 2}:
        raise ValueError("classes")
    for char in lists.values():
        for activity in char["availableActivities"]:
            public_hash(activity["activityHash"])
        for link in char.get("availableActivityInteractables", []):
            public_hash(link["activityInteractableHash"])
            if type(link["activityInteractableElementIndex"]) is not int:
                raise ValueError("invalid index")
    return list(lists.values())


def inventory(obs):
    payload = original(obs)
    vendors = payload["vendors"]["data"]
    if not isinstance(vendors, dict) or len(vendors) < MIN_VENDORS or obs.coverage.get("vendors") != "ok":
        raise ValueError("vendors")
    if XUR not in vendors:
        return None
    if vendors[XUR].get("enabled") is not True or obs.coverage.get("sales") != "ok":
        raise ValueError("unverified inventory")
    sales = payload["sales"]["data"][XUR]["saleItems"]
    categories = payload["categories"]["data"][XUR]["categories"]
    order = [str(i) for group in categories for i in group["itemIndexes"]]
    if not sales or set(order) != set(sales) or len(order) != len(sales):
        raise ValueError("sales")
    return [public_hash(sales[i]["itemHash"]) for i in order]


def analyze(cursor, capture, days):
    profiles, sales = {}, {}
    for day, observations in days.items():
        try:
            profiles[day] = profile_data(observations["profile"])
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            print(day, "incomplete profile")
        try:
            sales[day] = [inventory(observations[f"class_{i}"]) for i in range(3)]
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            print(day, "incomplete vendors")

    characters = [char for group in profiles.values() for char in group]
    links = {(v["activityInteractableHash"], v["activityInteractableElementIndex"])
             for char in characters for v in char.get("availableActivityInteractables", [])}
    interactables = definitions(cursor, capture, "DestinyActivityInteractableDefinition", {h for h, _ in links})
    linked = set()
    for h, index in links:
        entries = interactables.get(h, {}).get("entries", [])
        if 0 <= index < len(entries) and entries[index].get("activityHash"):
            linked.add(entries[index]["activityHash"])
        else:
            print("REVIEW interactable", h)
    hashes = {a["activityHash"] for char in characters for a in char["availableActivities"]}
    activities = definitions(cursor, capture, "DestinyActivityDefinition", hashes | linked)
    types = {h: v.get("activityTypeHash") for h, v in activities.items()}
    changed = {h for h in DAILY.intersection(activities)
               if activities[h].get("matchmaking", {}).get("maxPlayers") !=
               (8 if h in {2773684844, 3918309429} else 6)}
    if IRON in activities and activities[IRON].get("directActivityModeType") != 88:
        changed.add(IRON)
    print("Manifest", capture, "interactables", len(links), "linked sectors",
          sorted(h for h in linked if types.get(h) == 103143560), "unresolved", len(linked - types.keys()))
    print("daily capacities", {h: activities[h].get("matchmaking", {}).get("maxPlayers") for h in sorted(DAILY.intersection(activities))})
    items = definitions(cursor, capture, "DestinyInventoryItemDefinition",
                        {i for group in sales.values() for sale in group if sale for i in sale})
    for day in days:
        row = {}
        if day in profiles and all(types.get(a["activityHash"]) and a["activityHash"] not in changed
                                   for char in profiles[day] for a in char["availableActivities"]):
            variants = [signals(char["availableActivities"], types) for char in profiles[day]]
            if variants[0] == variants[1] == variants[2]:
                row.update(variants[0])
            else:
                print(day, "class disagreement", [k for k in variants[0] if len({str(v[k]) for v in variants}) > 1])
        if day in sales:
            groups = sales[day]
            if all(group is None for group in groups):
                row["xur"] = False
            elif all(groups) and all(i in items for group in groups for i in group):
                row["xur"] = True
                armor = [[(i, items[i].get("classType")) for i in group
                          if items[i].get("itemType") == 2 and items[i].get("inventory", {}).get("tierType") == 6]
                         for group in groups]
                if armor[0] == armor[1] == armor[2] and {cls for _, cls in armor[0]} == {0, 1, 2}:
                    row["armor"] = armor[0]
        yield day, row


def audit():
    from django.db import connection, transaction
    from admin_portal.operations.models import LiveObservation

    days = defaultdict(dict)
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        observations = LiveObservation.objects.filter(
            cycle__reset_day__range=(START, TARGET), source__in=["profile", "character_vendors"],
            status="published",
        ).select_related("cycle")
        for obs in observations:
            day = obs.cycle.reset_day
            start = datetime.combine(day, time(17), timezone.utc)
            if obs.published_at and start <= obs.published_at < start + timedelta(days=1):
                days[day][obs.scope_key] = obs
        batches = defaultdict(dict)
        for day, group in days.items():
            captures = {obs.manifest_capture_id for obs in group.values()}
            if len(captures) == 1 and None not in captures:
                batches[captures.pop()][day] = group
            else:
                print(day, "inconsistent Manifest")
        rows = {day: row for cap, batch in batches.items() for day, row in analyze(cursor, cap, batch)}

    visits = {}
    counts = Counter()
    for day, row in sorted(rows.items()):
        errors = issues(day, row)
        if errors:
            print(day, "review", errors, row.get("unknown", []))
        if row.get("armor"):
            friday = day - timedelta(days=(day.weekday() - 4) % 7)
            if visits.setdefault(friday, row["armor"]) != row["armor"]:
                print(day, "inventory changed")
        counts.update({"profiles": int(bool(row.get("portal"))), "exotic": len(row.get("exotic", [])),
                       "trials": int(row.get("trials", False)), "iron": int(row.get("control", False)),
                       "xur": int(row.get("xur", False)), "sectors": len(row.get("sectors", []))})
    if rows:
        print("missing", [str(START + timedelta(days=i)) for i in range((max(rows) - START).days + 1)
                          if START + timedelta(days=i) not in rows])
    print("days", len(rows), dict(counts))
    for day, selection in featured(visits):
        print(day, "featured", selection)
    print("expected", TARGET, expected(TARGET))
    if TARGET not in rows and TARGET not in days:
        print("PENDING", TARGET)
    elif TARGET not in rows:
        print("REVIEW Manifest", TARGET)
    else:
        print("observed", TARGET, rows[TARGET])
        print("REVIEW" if issues(TARGET, rows[TARGET]) else "HYPOTHESES MATCH (account sample only)", TARGET)


if __name__ == "django.core.management.commands.shell":
    audit()
