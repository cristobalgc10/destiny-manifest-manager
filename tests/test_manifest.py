import json
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from manifest_manager.archive import ArchiveError, ArchiveReader, inspect_archive, rows_from_archive
from manifest_manager.diff import classify_change, field_changes


def make_archive(directory: Path, tables: dict[str, list[tuple[int, dict]]]) -> Path:
    db_path = directory / "world.sqlite"
    with closing(sqlite3.connect(db_path)) as db:
        for table, rows in tables.items():
            db.execute(f'CREATE TABLE "{table}" (id INTEGER PRIMARY KEY, json TEXT NOT NULL)')
            db.executemany(
                f'INSERT INTO "{table}" (id, json) VALUES (?, ?)',
                [(key, json.dumps(body)) for key, body in rows],
            )
        db.commit()
    archive = directory / "world.content"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(db_path, "world.sqlite")
    return archive


class ArchiveTests(unittest.TestCase):
    def test_reader_extracts_once_and_preserves_empty_table_and_blob(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "world.sqlite"
            with closing(sqlite3.connect(db_path)) as db:
                db.execute('CREATE TABLE "Future" (id INTEGER PRIMARY KEY, json TEXT NOT NULL)')
                db.execute('CREATE TABLE "Items" (id INTEGER PRIMARY KEY, json TEXT NOT NULL, payload BLOB)')
                db.execute('INSERT INTO "Items" VALUES (1, ?, ?)', ('{"name":"A"}', b"\x00\xff"))
                db.commit()
            archive = root / "world.content"
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.write(db_path, "world.sqlite")
            from manifest_manager.archive import _open_sqlite
            with patch("manifest_manager.archive._open_sqlite", wraps=_open_sqlite) as opened:
                with ArchiveReader(archive) as reader:
                    self.assertEqual(reader.info.table_counts["Future"], 0)
                    rows = list(reader.rows())
            self.assertEqual(opened.call_count, 1)
            self.assertEqual(rows[0].columns["payload"], {"base64": "AP8="})

    def test_discovers_new_tables_and_preserves_nested_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = make_archive(
                Path(tmp),
                {
                    "DestinyInventoryItemDefinition": [(7, {"hash": 7, "display": {"name": "Espada"}})],
                    "FutureDefinition": [(9, {"nested": [1, {"newField": True}]})],
                },
            )
            info = inspect_archive(archive)
            rows = list(rows_from_archive(archive))
            self.assertEqual(info.table_counts, {"DestinyInventoryItemDefinition": 1, "FutureDefinition": 1})
            self.assertEqual(rows[1].key, "9")
            self.assertEqual(rows[1].body["nested"][1]["newField"], True)

    def test_rejects_table_without_stable_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "world.sqlite"
            with closing(sqlite3.connect(db_path)) as db:
                db.execute('CREATE TABLE "Unkeyed" (json TEXT)')
                db.execute('INSERT INTO "Unkeyed" VALUES (?)', ('{"a": 1}',))
                db.commit()
            archive = Path(tmp) / "world.content"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.write(db_path, "world.sqlite")
            with self.assertRaises(ArchiveError):
                inspect_archive(archive)

    def test_rejects_malformed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "world.sqlite"
            with closing(sqlite3.connect(db_path)) as db:
                db.execute('CREATE TABLE "Bad" (id INTEGER PRIMARY KEY, json TEXT)')
                db.execute('INSERT INTO "Bad" VALUES (1, ?)', ('{broken',))
                db.commit()
            archive = Path(tmp) / "world.content"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.write(db_path, "world.sqlite")
            with self.assertRaises(ArchiveError):
                list(rows_from_archive(archive))


class DiffTests(unittest.TestCase):
    def test_field_diff_reports_escaped_paths_and_old_new_values(self):
        old = {"a/b": {"name": "Old"}, "stats": [1, 2]}
        new = {"a/b": {"name": "New"}, "stats": [1, 3], "extra": None}
        self.assertEqual(
            field_changes(old, new),
            [
                {"path": "/a~1b/name", "old": "Old", "new": "New"},
                {"path": "/extra", "old_missing": True, "new": None},
                {"path": "/stats/1", "old": 2, "new": 3},
            ],
        )

    def test_reappearance_is_not_new(self):
        self.assertEqual(classify_change(False, True, True, False), "reappeared")
        self.assertEqual(classify_change(False, True, False, False), "added")
        self.assertEqual(classify_change(True, False, True, False), "removed")
        self.assertEqual(classify_change(True, True, True, True), "modified")


if __name__ == "__main__":
    unittest.main()
