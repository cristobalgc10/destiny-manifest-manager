"""Manifest definitions of a public page, read in batches and remembered per connection (ADR-0023)."""

from __future__ import annotations

import json

# shortcut: forgets everything at once when full (about 55 MB); drop the oldest if crawlers fill it often.
KEPT_REVISIONS = 30_000

PRESENT = """WITH wanted(locale, type, key, capture_id) AS (
      SELECT * FROM unnest(%s::text[], %s::text[], %s::text[], %s::bigint[]))
    SELECT w.locale, w.type, w.key, w.capture_id, p.revision_id FROM wanted w
    JOIN presence p ON p.locale=w.locale AND p.type=w.type AND p.key=w.key AND p.from_capture<=w.capture_id
      AND (p.until_capture IS NULL OR p.until_capture>w.capture_id)"""
WHOLE = "SELECT id, body::text AS body FROM revision WHERE id=ANY(%s)"
# The fields that public pages show of a related item, vendor or activity: a tenth of their definition.
REDUCED = """SELECT r.id, (CASE
      WHEN r.type='DestinyPlugSetDefinition' THEN jsonb_build_object('reusablePlugItems', (
        SELECT jsonb_agg(jsonb_build_object('plugItemHash', option->'plugItemHash'))
        FROM jsonb_path_query(r.body, '$.reusablePlugItems[*]') AS option))
      WHEN r.type IN ('DestinyInventoryItemDefinition', 'DestinyVendorDefinition', 'DestinyActivityDefinition')
        AND jsonb_typeof(r.body)='object'
        THEN (SELECT jsonb_strip_nulls(to_jsonb(d)) FROM jsonb_to_record(r.body) AS d(
          "displayProperties" jsonb, "screenshot" jsonb, "itemTypeDisplayName" jsonb, "itemType" jsonb,
          "classType" jsonb, "inventory" jsonb, "investmentStats" jsonb, "locations" jsonb,
          "pgcrImage" jsonb, "activityModeTypes" jsonb, "isPvP" jsonb))
      ELSE r.body END)::text AS body
    FROM revision r WHERE r.id=ANY(%s)"""


class Definitions:
    """Definitions of one page, addressed as (locale, table, key, capture)."""

    def __init__(self, store, found=None):
        self.store = store
        self.found = {} if found is None else found
        self.missing = set()

    def get(self, locale, table, key, capture_id):
        """Answer like ``Store.get``, without a query. An address not loaded yet is noted as missing."""
        address = (locale, table, str(key), capture_id)
        if address not in self.found:
            self.missing.add(address)
        return self.found.get(address)

    def load(self, addresses, whole=False):
        """Read what is not loaded yet in two statements: which revisions, and the bodies never read before.

        A published revision never changes, so the connection remembers its reduced body. As text it takes a
        third of the memory and no page can alter it. ``whole`` reads complete bodies, also of what was
        already loaded, and does not remember them: some take 600 KB."""
        wanted = {address for address in addresses if whole or address not in self.found}
        self.found.update(dict.fromkeys(wanted))
        wanted = [address for address in wanted if address[3] is not None]
        if not wanted:
            return
        rows = self.store.connection.execute(PRESENT, [list(column) for column in zip(*wanted)]).fetchall()
        ids = {row["revision_id"] for row in rows}
        bodies = {} if whole else self.store.revisions
        unread = ids - bodies.keys()
        if len(bodies) + len(unread) > KEPT_REVISIONS:
            bodies.clear()
            unread = ids
        if unread:
            read = self.store.connection.execute(WHOLE if whole else REDUCED, (list(unread),)).fetchall()
            bodies.update((row["id"], row["body"]) for row in read)
        records = {id: {"body": json.loads(bodies[id]), "revision_id": id} for id in ids}
        for row in rows:
            self.found[(row["locale"], row["type"], row["key"], row["capture_id"])] = records[row["revision_id"]]

    def resolve(self, project):
        """Repeat a projection until it finds every definition it asks for: one batch per round."""
        while True:
            result = project()
            if not self.missing:
                return result
            missing, self.missing = self.missing, set()
            self.load(missing)
