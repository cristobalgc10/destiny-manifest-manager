"""Resolve the Destiny 2 agenda from one cycle's observations (ADR-0022).

Only observed content is ever returned. The rotations below are hypotheses used
to warn the administrator; they never fill a gap. No network and no database.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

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
# Always challenged, so they are not part of the featured rotation.
PERMANENT = frozenset({1044919065, 3817322389, 2727361621})
WEEKLY = (2414366406, 2731120265, 3861074991, 2679233434, 1438876571,
          3866751775, 2855477577, 1784390328, 357861099)
# 28 days from DAY_ZERO; None is a Trials day.
DAILY_CYCLE = (
    2459426953, 2773684844, 4288724222, 3078484283, 3918309429, 3078484283, 3814447687,
    3918309429, None, None, None, None, 2585014358, 4288724222,
    2459426953, None, None, None, None, 2792232159, 4288724222,
    2773684844, None, None, None, None, 1548376125, 2585014358,
)
DAILY = frozenset(DAILY_CYCLE) - {None}
BANNER = (2570433546, 2684393063, 2454074184)
OTHER_PVP = frozenset({2546271325, 3959500077, 3986076500, 814159553})
PARTITION_LINK = "2913103485"
GRANDMASTER_OBJECTIVE = 3511848321
# Minimum seen across the archived character vendor lists; fewer means a truncated answer.
MIN_VENDORS = 228

RAID_TYPE, DUNGEON_TYPE = 2043403989, 608898761
CRUCIBLE_TYPE, IRON_TYPE, TRIALS_TYPE = 4088006058, 2371050408, 2112637710
# Nightfall and Vanguard strikes, replaced by Operations in 9.7.0 but still returned.
LEGACY_TYPES = frozenset({575572995, 4110605575})
LEGACY_PLAYLISTS = frozenset({743628305})

WEEK_ZERO, DAY_ZERO = date(2026, 9, 22), date(2026, 9, 24)
CLASSES = {0, 1, 2}

# (days per step, steps). Each step lists the hashes active at once.
ROTATIONS = {
    "grandmaster": (7, ((3890808539,), (461602663,), (122763493,), (2557918592,), (3546656893,), (1928490084,))),
    "partition": (7, ((708242452,), (1026439577,), (227379247,))),
    "simulation": (7, ((1262994080,), (2361093350,), (3784931086,))),
    "altars": (7, ((998325556, 998325557), (998325554, 998325556), (998325554, 998325559), (998325557, 998325559))),
    "nullification": (7, ((2307304497,), (1307933814,), (883763122,), (2301670494,))),
    "lightfall": (7, ((1257086861,), (1565392033,), (1267275763,), (2098315979,), (2489923989,))),
    "witch_queen": (7, ((3812636525,), (152188956,), (1993808635,), (2625796056,), (3774457183,), (2001192202,))),
    "wellspring": (1, ((3333680772,), (201280774,), (2948928434,), (54269080,))),
    "terminal": (1, ((2375923691,), (681459255,), (508116160,))),
}
# Advanced stands for the Advanced, Expert and Master versions of a campaign mission.
MISSION_VARIANTS = (
    (1257086861, 1257086860, 1257086859), (1565392033, 1565392032, 1565392039),
    (1267275763, 1267275762, 1267275765), (2098315979, 2098315978, 2098315981),
    (2489923989, 2489923988, 2489923987), (3812636525, 3812636524, 3812636523),
    (152188956, 152188957, 152188954), (1993808635, 1993808634, 1993808637),
    (2625796056, 2625796057, 2625796062), (3774457183, 3774457182, 3774457177),
    (2001192202, 2001192203, 2001192204),
)
CANONICAL = {variant: group[0] for group in (*RAIDS, *DUNGEONS, *MISSION_VARIANTS) for variant in group}


@dataclass(frozen=True)
class Block:
    state: str  # confirmed, absent or no_data
    hashes: tuple = ()
    reason: str = ""  # for no_data: missing_source or unrecognized
    review: tuple = ()  # hashes an administrator should classify; never public


def expected(day: date) -> dict:
    """Hashes each block should show, by hypothesis. An empty tuple means absent."""
    week = (day - WEEK_ZERO).days // 7
    banner = week % 4 == 0
    # Week 1 was Momentum Control (index 3). Skip each intervening Banner.
    weekly = WEEKLY[(3 + week - 1 - week // 4) % len(WEEKLY)]
    weekend = day.weekday() in (4, 5, 6, 0)
    daily = DAILY_CYCLE[(day - DAY_ZERO).days % len(DAILY_CYCLE)]
    result = {
        "raids": [RAIDS[i % len(RAIDS)][0] for i in (2 * week, 2 * week + 1)],
        "dungeons": [DUNGEONS[i][0] for i in PAIRS[(week - 1) % len(PAIRS)]],
        "weekly": [] if banner else [weekly],
        "iron_banner": [IRON, BANNER[(week // 4) % len(BANNER)]] if banner else [],
        "trials": [TRIALS] if weekend and not banner else [],
        "daily": [daily] if daily else [],
        "xur": [int(XUR)] if weekend else [],
    }
    for key, (days, steps) in ROTATIONS.items():
        step = week if days == 7 else (day - DAY_ZERO).days
        result[key] = steps[step % len(steps)]
    return {key: tuple(sorted(hashes)) for key, hashes in result.items()}


def cycle_inputs(day: date, observations) -> dict:
    """Activities, interactables and vendors by class, from rows published in this cycle."""
    start = datetime.combine(day, time(17), timezone.utc)
    activities, interactables, vendors = {}, {}, {}
    for row in observations:
        if (row.status != "published" or row.published_at is None
                or not start <= row.published_at < start + timedelta(days=1)):
            continue
        if row.source == "profile":
            for item in row.activities.all():
                activities.setdefault(item.class_type, []).append(item.data)
            interactables = {int(key): [tuple(pair) for pair in pairs]
                             for key, pairs in (row.interactables or {}).items()}
        elif row.source == "character_vendors":
            vendors[int(row.scope_key.removeprefix("class_"))] = {
                vendor.vendor_hash: vendor.enabled for vendor in row.vendors.all()}
    return {"activities": activities, "interactables": interactables, "vendors": vendors}


def _exactly(found, size, complete, unknown=()):
    """Confirm the expected number of hashes; anything else is not published."""
    if len(found) == size:
        return Block("confirmed", tuple(sorted(found)), review=tuple(sorted(unknown)))
    if not complete and len(found) < size and not unknown:
        return Block("no_data", reason="missing_source")
    return Block("no_data", reason="unrecognized", review=tuple(sorted({*found, *unknown})))


def _absent_if(proven, block):
    """Turn an empty result into an absence only when the evidence proves it."""
    return Block("absent") if proven and block.state == "no_data" and not block.review else block


def _xur(vendors):
    enabled = [found[XUR] for found in vendors.values() if XUR in found]
    if any(value is True for value in enabled):
        return Block("confirmed", (int(XUR),))
    if enabled:
        return Block("no_data", reason="unrecognized", review=(int(XUR),))
    if set(vendors) == CLASSES and all(len(found) >= MIN_VENDORS for found in vendors.values()):
        return Block("absent")
    return Block("no_data", reason="missing_source")


def resolve(activities, interactables, vendors, types, targets) -> dict:
    """Blocks from cycle_inputs plus two Manifest lookups.

    types: activity hash -> activity type hash.
    targets: (interactable hash, index) -> activity hash.
    """
    everything = [entry for group in activities.values() for entry in group]
    entries = [entry for entry in everything if type(entry.get("activityHash")) is int]
    complete = set(activities) == CLASSES and len(entries) == len(everything)
    present = {entry["activityHash"] for entry in entries}
    challenged = {entry["activityHash"] for entry in entries if entry.get("challenges")}
    focused = {entry["activityHash"] for entry in entries if entry.get("isFocusedActivity")}
    untyped = {key for key in present if types.get(key) is None}

    def unknown(hashes, kind, known):
        # An untyped hash could belong to any family.
        return {key for key in hashes if types.get(key) in (None, kind) and key not in known}

    def canonical(hashes, groups):
        return {group[0] for group in groups if hashes.intersection(group)}

    blocks = {}
    for key, groups, kind in (("raids", RAIDS, RAID_TYPE), ("dungeons", DUNGEONS, DUNGEON_TYPE)):
        blocks[key] = _exactly(canonical(challenged, groups), 2, complete,
                               unknown(challenged, kind, PERMANENT | CANONICAL.keys()))

    # An unclassified mode could be the event itself, so it rules out an absence.
    new_trials = unknown(present, TRIALS_TYPE, {TRIALS})
    blocks["trials"] = _absent_if(complete, _exactly(present & {TRIALS}, 1, complete, new_trials))
    new_iron = unknown(present, IRON_TYPE, {IRON, *BANNER})
    blocks["iron_banner"] = _absent_if(complete, _exactly(present & {IRON, *BANNER}, 2, complete, new_iron))
    new_modes = unknown(present, CRUCIBLE_TYPE, DAILY | OTHER_PVP | set(WEEKLY))
    # The event replaces these playlists, so its presence is what proves they are gone.
    for key, modes, event in (("weekly", WEEKLY, "iron_banner"), ("daily", DAILY, "trials")):
        blocks[key] = _absent_if(complete and blocks[event].state == "confirmed",
                                 _exactly(present.intersection(modes), 1, complete, new_modes))

    grandmaster = {entry["activityHash"] for entry in entries for challenge in entry.get("challenges") or ()
                   if (challenge.get("objective") or {}).get("objectiveHash") == GRANDMASTER_OBJECTIVE}
    # An unresolved link is reported by its own hash.
    linked = {targets.get((key, index)) or int(key) for pairs in interactables.values()
              for key, index in pairs if key == PARTITION_LINK}
    for key, (_, steps) in ROTATIONS.items():
        source, whole = {"grandmaster": (grandmaster, complete),
                         "partition": (linked, set(interactables) == CLASSES)}.get(key, (present, complete))
        source = {CANONICAL.get(value, value) for value in source}
        known = {value for step in steps for value in step}
        extra = source - known if key in ("grandmaster", "partition") else ()
        blocks[key] = _exactly(source & known, len(steps[0]), whole, extra)

    shown = {key for key in focused - untyped - LEGACY_PLAYLISTS if types[key] not in LEGACY_TYPES}
    unclassified = (focused & untyped) - LEGACY_PLAYLISTS
    # There is no fixed size to check, so neither a partial capture nor an unclassified hash can confirm this list.
    if complete and unclassified:
        blocks["featured"] = Block("no_data", reason="unrecognized", review=tuple(sorted(shown | unclassified)))
    else:
        blocks["featured"] = (_exactly(shown, len(shown) or 1, True) if complete
                              else Block("no_data", reason="missing_source"))
    blocks["xur"] = _xur(vendors)
    return blocks


def mismatches(day: date, blocks: dict) -> list:
    """Blocks that contradict the rotation or no longer fit it. A missing source is neither."""
    rotation = expected(day)
    return [key for key, block in blocks.items()
            if block.reason == "unrecognized" and block.review
            or block.reason != "missing_source" and key in rotation and block.hashes != rotation[key]]
