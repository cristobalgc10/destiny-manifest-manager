"""Acceptance tests for GET /api/public/agenda/ (ADR-0022). Run only against the disposable test database."""

import json
import os
import re
import threading
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import psycopg
from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from manifest_manager.store import Store

from admin_portal.operations import agenda
from admin_portal.operations.catalog import _database_url
from admin_portal.operations.models import LiveActivity, LiveCycle, LiveObservation, LiveVendor
from admin_portal.operations.tests.helpers import reset_manifest_store

DAY = date(2026, 12, 22)
RESET = datetime(2026, 12, 23, 17, tzinfo=timezone.utc)
NOW = datetime(2026, 12, 22, 18, tzinfo=timezone.utc)
PROFILE_AT = datetime(2026, 12, 22, 17, 1, 5, tzinfo=timezone.utc)
FEATURED, UNKNOWN_RAID = 77, 987654321
TIMESTAMP = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?\+00:00"

ROOT = {"schema_version", "scope", "valid_until", "blocks"}
BLOCK = {"block", "state", "updating", "observed_at", "items"}
ITEM = {"hash", "name", "image"}
NAMES = ["raids", "dungeons", "featured", "grandmaster", "crucible_weekly", "crucible_daily", "iron_banner",
         "trials", "partition", "simulation", "altars", "wellspring", "terminal", "nullification",
         "lightfall", "witch_queen", "xur"]


def check_contract(body):
    """Walk the whole response. Any key or value outside the allowlist raises."""
    def need(condition, where):
        if not condition:
            raise AssertionError(f"not allowed: {where}")

    need(set(body) == ROOT, f"root {sorted(body)}")
    need(body["schema_version"] == 1 and body["scope"] == "account", "schema_version or scope")
    need(re.fullmatch(TIMESTAMP, body["valid_until"]), "valid_until")
    need([block.get("block") for block in body["blocks"]] == NAMES, "block names")
    for block in body["blocks"]:
        need(set(block) == BLOCK, f"block {sorted(block)}")
        need(block["state"] in ("confirmed", "absent", "no_data"), "state")
        need(type(block["updating"]) is bool, "updating")
        need(bool(block["items"]) == (block["state"] == "confirmed"), "items without confirmation")
        if block["state"] == "no_data":
            need(block["observed_at"] is None, "observed_at without data")
        else:
            need(re.fullmatch(TIMESTAMP, block["observed_at"]), "observed_at")
        for item in block["items"]:
            need(set(item) == ITEM, f"item {sorted(item)}")
            need(type(item["hash"]) is str and re.fullmatch(r"\d{1,10}", item["hash"]), "hash")
            need(type(item["name"]) is str and item["name"], "name")
            need(type(item["image"]) is str
                 and re.fullmatch(r"(https://www\.bungie\.net/(common|img)/[^?#]*)?", item["image"]), "image")


class AgendaCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with Store(_database_url()) as store:
            store.initialize()

    def setUp(self):
        self.clean()
        self.addCleanup(self.clean)

    def clean(self):
        with Store(_database_url()) as store:
            reset_manifest_store(store)

    def define(self, rows):
        """Publish {(table, key): body or {locale: body}} as Manifest capture 1."""
        with Store(_database_url()) as store:
            run = store.connection.execute
            run("INSERT INTO capture(version, detected_at) VALUES ('test', now())")
            for (table, key), body in rows.items():
                for locale in ("es", "en"):
                    run("""WITH r AS (INSERT INTO revision(locale, type, key, digest, body, columns)
                               VALUES (%s, %s, %s, 'd', %s::jsonb, '{}') RETURNING id, locale, type, key)
                           INSERT INTO presence(locale, type, key, revision_id, from_capture)
                               SELECT locale, type, key, id, 1 FROM r""",
                        (locale, table, str(key), json.dumps(body.get(locale, body))))
            store.connection.commit()

    def seed(self, day=DAY, signal_class=None, xur=False, extra=(), untouched=0, unnamed=()):
        """One published cycle built from the day's rotation.

        signal_class puts every signal in one class only; untouched adds plain activities.
        """
        hashes = agenda.expected(day)
        challenged = {*hashes["raids"], *hashes["dungeons"], *hashes["grandmaster"], *extra}
        present = {key for name, group in hashes.items() if name not in ("partition", "xur") for key in group}
        present |= {FEATURED, *challenged}
        types = {**dict.fromkeys(present, 1), **dict.fromkeys(hashes["raids"] + tuple(extra), agenda.RAID_TYPE)}
        types.update(dict.fromkeys(range(1000, 1000 + untouched), 1))
        definitions = {("DestinyActivityDefinition", key): {
            "activityTypeHash": kind, "pgcrImage": f"/img/{key}.jpg",
            **{locale: {"activityTypeHash": kind, "pgcrImage": f"/img/{key}.jpg",
                        "displayProperties": {"name": f"{locale}-{key}"}} for locale in ("es", "en")}}
            for key, kind in {**types, hashes["partition"][0]: 1}.items() if key not in unnamed}
        definitions["DestinyActivityInteractableDefinition", agenda.PARTITION_LINK] = {
            "entries": [{}, {}, {"activityHash": hashes["partition"][0]}]}
        definitions["DestinyVendorDefinition", agenda.XUR] = {
            "displayProperties": {"name": "Xûr", "largeIcon": "/common/xur.png"}}
        self.define(definitions)

        cycle = LiveCycle.objects.create(reset_day=day)
        at = datetime(day.year, day.month, day.day, 17, 1, 5, tzinfo=timezone.utc)
        common = {"cycle": cycle, "status": "published", "manifest_capture_id": 1,
                  "last_error": "PRIVATE-ERROR", "coverage": {"PRIVATE-COVERAGE": 1}}
        classes = range(3)
        profile = LiveObservation.objects.create(
            source="profile", scope_key="profile", published_at=at, **common,
            interactables={str(n): [[agenda.PARTITION_LINK, 2]] if signal_class in (None, n) else [] for n in classes})
        rows = []
        for n in classes:
            shown = {*(present if signal_class in (None, n) else ()), *range(1000, 1000 + untouched)}
            for key in shown:
                objective = agenda.GRANDMASTER_OBJECTIVE if key in hashes["grandmaster"] else 1
                rows.append(LiveActivity(observation=profile, activity_hash=str(key), class_type=n, data={
                    "activityHash": key, "isFocusedActivity": key == FEATURED, "canLead": True, "canJoin": True,
                    "recommendedLight": 555444, "characterId": "2305843009300000001",
                    "requirements": "PRIVATE-REQUIREMENT",
                    "challenges": [{"objective": {"objectiveHash": objective, "progress": 666555}}]
                    if key in challenged else []}))
        LiveActivity.objects.bulk_create(rows)
        for n in classes:
            row = LiveObservation.objects.create(source="character_vendors", scope_key=f"class_{n}",
                                                 published_at=at + timedelta(seconds=10 * (n + 1)), **common)
            keys = [str(key) for key in range(agenda.MIN_VENDORS)] + ([agenda.XUR] if xur else [])
            LiveVendor.objects.bulk_create(LiveVendor(observation=row, vendor_hash=key, enabled=True) for key in keys)
        return hashes

    def get(self, query="", now=NOW):
        with patch("django.utils.timezone.now", return_value=now):
            return self.client.get(f"/api/public/agenda/{query}")

    def blocks(self, *args, **kwargs):
        response = self.get(*args, **kwargs)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        check_contract(body)
        return {block["block"]: block for block in body["blocks"]}

    def hashes(self, block):
        return {int(item["hash"]) for item in block["items"]}


class AgendaContentTests(AgendaCase):
    def test_publishes_what_the_cycle_observed(self):
        expected = self.seed()
        blocks = self.blocks()
        renamed = {"crucible_weekly": "weekly", "crucible_daily": "daily"}
        for name, block in blocks.items():
            with self.subTest(block=name):
                hashes = {FEATURED} if name == "featured" else set(expected[renamed.get(name, name)])
                self.assertEqual(self.hashes(block), hashes)
                self.assertEqual(block["state"], "confirmed" if hashes else "absent")
        self.assertEqual({name for name, block in blocks.items() if block["state"] == "absent"},
                         {"iron_banner", "trials", "xur"})

    def test_names_and_images_are_localized(self):
        self.seed()
        self.assertEqual(self.blocks()["featured"]["items"],
                         [{"hash": "77", "name": "es-77", "image": "https://www.bungie.net/img/77.jpg"}])
        self.assertEqual(self.blocks("?lang=en")["featured"]["items"][0]["name"], "en-77")

    def test_xur_is_a_vendor_dated_by_the_oldest_list(self):
        self.seed(xur=True)
        block = self.blocks()["xur"]
        self.assertEqual(block["items"], [{"hash": agenda.XUR, "name": "Xûr",
                                          "image": "https://www.bungie.net/common/xur.png"}])
        self.assertEqual(datetime.fromisoformat(block["observed_at"]), PROFILE_AT + timedelta(seconds=10))

    def test_hash_missing_from_the_manifest_uses_the_hash_as_name(self):
        raid = agenda.expected(DAY)["raids"][0]
        self.seed(unnamed={raid})
        item = next(item for item in self.blocks()["raids"]["items"] if item["hash"] == str(raid))
        self.assertEqual((item["name"], item["image"]), (str(raid), ""))

    def test_updating_marks_only_what_a_newer_manifest_or_capture_will_fill(self):
        def updating():
            return {name for name, block in self.blocks().items() if block["updating"]}

        raid = agenda.expected(DAY)["raids"][0]
        self.seed(unnamed={raid})
        LiveObservation.objects.filter(source="profile").update(
            interactables={str(n): [[agenda.PARTITION_LINK, 9]] for n in range(3)})
        self.assertEqual(self.blocks()["partition"]["state"], "no_data")
        self.assertIn("raids", updating())
        self.assertFalse(updating() & {"dungeons", "partition", "crucible_weekly", "crucible_daily", "xur"})
        LiveObservation.objects.filter(source="profile").update(status="pending")
        self.assertEqual(updating(), set(NAMES) - {"xur"})

    def test_known_day_is_not_updating(self):
        self.seed()
        self.assertFalse(any(block["updating"] for block in self.blocks().values()))

    def test_missing_profile_is_no_data(self):
        self.seed(xur=True)
        LiveObservation.objects.filter(source="profile").update(status="pending")
        states = {name: block["state"] for name, block in self.blocks().items()}
        self.assertEqual(states.pop("xur"), "confirmed")
        self.assertEqual(set(states.values()), {"no_data"})

    def test_malformed_activity_only_blocks_the_absences(self):
        self.seed()
        profile = LiveObservation.objects.get(source="profile")
        for data in ({}, {"activityHash": None}, {"activityHash": [1]}):
            with self.subTest(data=data):
                row = LiveActivity.objects.create(observation=profile, activity_hash="", class_type=0, data=data)
                blocks = self.blocks()
                self.assertEqual(blocks["raids"]["state"], "confirmed")
                self.assertEqual(blocks["trials"]["state"], "no_data")
                row.delete()


class AgendaPrivacyTests(AgendaCase):
    def test_contract_check_rejects_an_extra_field_at_every_level(self):
        self.seed()
        body = self.get().json()
        check_contract(body)
        confirmed = next(i for i, block in enumerate(body["blocks"]) if block["items"])
        for pick in (lambda b: b, lambda b: b["blocks"][confirmed], lambda b: b["blocks"][confirmed]["items"][0]):
            changed = json.loads(json.dumps(body))
            pick(changed)["class_type"] = 1
            with self.assertRaises(AssertionError):
                check_contract(changed)

    def test_no_private_value_reaches_the_response(self):
        self.seed(extra=(UNKNOWN_RAID,), xur=True)
        response = self.get()
        check_contract(response.json())
        text = response.content.decode()
        for private in ("PRIVATE", "2305843009300000001", "666555", "555444", str(UNKNOWN_RAID),
                        str(agenda.GRANDMASTER_OBJECTIVE), agenda.PARTITION_LINK, "review", "reason",
                        "unrecognized", "missing_source", "class", "progress", "canLead"):
            with self.subTest(private=private):
                self.assertNotIn(private, text)

    def test_unresolved_partition_does_not_reveal_the_link(self):
        self.seed()
        LiveObservation.objects.filter(source="profile").update(
            interactables={str(n): [[agenda.PARTITION_LINK, 9]] for n in range(3)})
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(agenda.PARTITION_LINK, response.content.decode())
        self.assertEqual(self.blocks()["partition"]["state"], "no_data")

    def test_observation_does_not_reveal_which_class_saw_it(self):
        bodies = []
        for n in range(3):
            self.seed(signal_class=n)
            self.assertEqual(self.blocks()["altars"]["state"], "confirmed")
            bodies.append(self.get().content)
            LiveVendor.objects.all().delete()
            LiveObservation.objects.all().delete()
            LiveCycle.objects.all().delete()
            self.clean()
        self.assertEqual(len(set(bodies)), 1)

    def test_a_contradicted_rotation_is_not_mentioned(self):
        # Published as observed: the reader never learns that the forecast was another one.
        self.seed()
        with patch.object(agenda, "expected", side_effect=AssertionError("forecast used")), \
                patch.object(agenda, "mismatches", side_effect=AssertionError("mismatches used")):
            self.blocks()


class AgendaExpiryTests(AgendaCase):
    def test_previous_cycle_disappears_exactly_at_the_reset(self):
        self.seed(xur=True)
        before = self.get(now=RESET - timedelta(seconds=1)).json()
        self.assertEqual(datetime.fromisoformat(before["valid_until"]), RESET)
        self.assertIn("confirmed", {block["state"] for block in before["blocks"]})
        after = self.get(now=RESET)
        check_contract(after.json())
        self.assertEqual({block["state"] for block in after.json()["blocks"]}, {"no_data"})
        self.assertEqual(datetime.fromisoformat(after.json()["valid_until"]), RESET + timedelta(days=1))

    def test_cache_never_outlives_the_cycle(self):
        for left, age in ((3600, 60), (60, 60), (59.9, 59), (10, 10), (0.5, 0)):
            with self.subTest(left=left):
                response = self.get(now=RESET - timedelta(seconds=left))
                self.assertEqual(response["Cache-Control"], f"public, max-age={age}")

    def test_time_spent_building_counts_against_the_cache(self):
        clock = [RESET - timedelta(seconds=10), RESET - timedelta(seconds=4)]
        with patch("django.utils.timezone.now", side_effect=lambda: clock.pop(0) if len(clock) > 1 else clock[0]):
            response = self.client.get("/api/public/agenda/")
        self.assertEqual(response["Cache-Control"], "public, max-age=4")


class AgendaCostTests(AgendaCase):
    def cost(self, untouched):
        self.seed(untouched=untouched)
        real, manifest = psycopg.Connection.execute, []

        def execute(conn, *args, **kwargs):
            manifest.append(args[0])
            return real(conn, *args, **kwargs)
        with patch.object(psycopg.Connection, "execute", execute), CaptureQueriesContext(connection) as django:
            self.blocks()
        return len(manifest), len(django)

    def test_queries_do_not_grow_with_the_profile(self):
        small = self.cost(0)
        LiveVendor.objects.all().delete()
        LiveObservation.objects.all().delete()
        LiveCycle.objects.all().delete()
        self.clean()
        self.assertEqual(self.cost(400), small)
        self.assertLessEqual(sum(small), 12)

    def test_slow_observations_time_out_with_503(self):
        table = LiveObservation._meta.db_table
        with psycopg.connect(_database_url()) as other, patch.dict(os.environ, PUBLIC_STATEMENT_TIMEOUT_MS="200"):
            other.execute(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE")
            # Without the public limit, releasing the lock ends the wait and the request answers 200.
            timer = threading.Timer(3, other.rollback)
            timer.start()
            try:
                response = self.get()
            finally:
                timer.cancel()
                timer.join()
        self.assertEqual((response.status_code, response.json()), (503, {"error": "timeout"}))


class AgendaRequestTests(SimpleTestCase):
    def test_invalid_language_and_writes_are_rejected(self):
        response = self.client.get("/api/public/agenda/?lang=fr")
        self.assertEqual((response.status_code, response.json()), (400, {"error": "unsupported_language"}))
        self.assertEqual(self.client.post("/api/public/agenda/").status_code, 405)

    def test_openapi_describes_exactly_the_allowlist(self):
        spec = self.client.get("/api/public/openapi.json").json()
        operation = spec["paths"]["/api/public/agenda/"]["get"]
        self.assertEqual(set(operation["responses"]), {"200", "400", "503"})
        self.assertEqual(operation["responses"]["200"]["content"]["application/json"]["schema"],
                         {"$ref": "#/components/schemas/Agenda"})
        root = spec["components"]["schemas"]["Agenda"]
        block = root["properties"]["blocks"]["items"]
        item = block["properties"]["items"]["items"]
        for schema, allowed in ((root, ROOT), (block, BLOCK), (item, ITEM)):
            self.assertEqual((set(schema["properties"]), set(schema["required"])), (allowed, allowed))
            self.assertIs(schema["additionalProperties"], False)
        self.assertEqual(block["properties"]["block"]["enum"], NAMES)
        self.assertEqual(block["properties"]["state"]["enum"], ["confirmed", "absent", "no_data"])
