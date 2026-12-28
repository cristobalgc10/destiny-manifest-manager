from __future__ import annotations

import json
import sys
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .archive import ArchiveInfo, ManifestRow, file_sha256
from .metrics import PhaseMetric, emit_metric
from .source import validate_locale
from .version import processor_version


# The items that a vendor definition lists and that an activity or milestone rewards, as text[]. The two indexes
# below answer them without reading any body, so the public item page must use these same expressions (ADR-0023).
# Only numbers: an unexpected value must never stop a publication because it does not fit in an index.
VENDOR_ITEMS = """string_to_array(translate(jsonb_path_query_array(
    body, '$.itemList[*].itemHash ? (@.type() == "number")')::text, '[] ', ''), ',')"""
REWARD_ITEMS = """string_to_array(translate(jsonb_path_query_array(
    body->'rewards', '$.**.rewardItems[*].itemHash ? (@.type() == "number")')::text, '[] ', ''), ',')"""

SCHEMA_SQL = f"""
CREATE TABLE IF NOT EXISTS import_run (
    id uuid PRIMARY KEY, version text NOT NULL, started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz, status text NOT NULL, error text
);
CREATE TABLE IF NOT EXISTS import_phase (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES import_run(id) ON DELETE CASCADE,
    locale text, phase text NOT NULL, status text NOT NULL,
    started_at timestamptz NOT NULL, finished_at timestamptz,
    duration_seconds double precision, rows bigint, bytes bigint, error text
);
CREATE INDEX IF NOT EXISTS import_phase_run_order ON import_phase(run_id, id);
CREATE TABLE IF NOT EXISTS capture (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    version text NOT NULL, detected_at timestamptz NOT NULL,
    published_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS capture_source (
    capture_id bigint NOT NULL REFERENCES capture(id), locale text NOT NULL,
    source_path text NOT NULL, archive_path text NOT NULL, sha256 text NOT NULL,
    size_bytes bigint NOT NULL, table_counts jsonb NOT NULL, schemas jsonb NOT NULL,
    PRIMARY KEY (capture_id, locale)
);
CREATE TABLE IF NOT EXISTS revision (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    locale text NOT NULL, type text NOT NULL, key text NOT NULL, digest text NOT NULL,
    body jsonb NOT NULL, columns jsonb NOT NULL,
    UNIQUE (locale, type, key, digest)
);
CREATE TABLE IF NOT EXISTS presence (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    locale text NOT NULL, type text NOT NULL, key text NOT NULL,
    revision_id bigint NOT NULL REFERENCES revision(id),
    from_capture bigint NOT NULL REFERENCES capture(id),
    until_capture bigint REFERENCES capture(id)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_current_presence ON presence(locale, type, key)
    WHERE until_capture IS NULL;
CREATE INDEX IF NOT EXISTS presence_history_lookup ON presence(locale, type, key, from_capture, until_capture);
CREATE TABLE IF NOT EXISTS change_event (
    capture_id bigint NOT NULL REFERENCES capture(id), locale text NOT NULL,
    type text NOT NULL, key text NOT NULL, kind text NOT NULL,
    old_revision bigint REFERENCES revision(id), new_revision bigint REFERENCES revision(id),
    PRIMARY KEY (capture_id, locale, type, key)
);
CREATE INDEX IF NOT EXISTS change_event_item_lookup ON change_event(locale, type, key, capture_id);
CREATE INDEX IF NOT EXISTS presence_revision_lookup ON presence(revision_id);
CREATE TABLE IF NOT EXISTS catalog_pointer (
    id integer PRIMARY KEY CHECK (id = 1), capture_id bigint NOT NULL REFERENCES capture(id)
);
CREATE TABLE IF NOT EXISTS stage_row (
    run_id uuid NOT NULL REFERENCES import_run(id), locale text NOT NULL,
    type text NOT NULL, key text NOT NULL, digest text NOT NULL,
    body jsonb NOT NULL, columns jsonb NOT NULL,
    PRIMARY KEY (run_id, locale, type, key)
);
DO $$
BEGIN
    -- ALTER TABLE takes an exclusive lock even with IF NOT EXISTS; only run it
    -- when the column is missing so routine initialize() never queues behind a
    -- publication or blocks portal reads (ADR-0021). IF NOT EXISTS inside the
    -- check covers two processes upgrading the same legacy database at once.
    IF NOT EXISTS (SELECT 1 FROM pg_attribute
                   WHERE attrelid = 'import_run'::regclass AND attname = 'processor_version' AND NOT attisdropped) THEN
        ALTER TABLE import_run ADD COLUMN IF NOT EXISTS processor_version text;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_attribute
                   WHERE attrelid = 'capture'::regclass AND attname = 'processor_version' AND NOT attisdropped) THEN
        ALTER TABLE capture ADD COLUMN IF NOT EXISTS processor_version text;
    END IF;
    -- CREATE INDEX IF NOT EXISTS would also wait for the publication that is filling revision.
    IF to_regclass('revision_vendor_items') IS NULL THEN
        CREATE INDEX IF NOT EXISTS revision_vendor_items ON revision USING gin (({VENDOR_ITEMS}))
            WHERE type = 'DestinyVendorDefinition' AND locale IN ('es', 'en');
    END IF;
    IF to_regclass('revision_reward_items') IS NULL THEN
        CREATE INDEX IF NOT EXISTS revision_reward_items ON revision USING gin (({REWARD_ITEMS}))
            WHERE type IN ('DestinyActivityDefinition', 'DestinyMilestoneDefinition') AND locale IN ('es', 'en');
    END IF;
END
$$;
"""


class Store:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.connection = None
        self.progress_connection = None

    def __enter__(self) -> "Store":
        import psycopg
        from psycopg.rows import dict_row

        self.connection = psycopg.connect(self.database_url, row_factory=dict_row)
        return self

    def __exit__(self, exc_type, exc, traceback):
        if self.connection:
            self.connection.close()
        if self.progress_connection:
            self.progress_connection.close()

    def initialize(self) -> None:
        self.connection.execute(SCHEMA_SQL)
        self.connection.commit()

    def acquire_lock(self) -> bool:
        row = self.connection.execute("SELECT pg_try_advisory_lock(615038746)").fetchone()
        self.connection.commit()
        return row["pg_try_advisory_lock"]

    def release_lock(self) -> None:
        self.connection.execute("SELECT pg_advisory_unlock(615038746)")
        self.connection.commit()

    def recover_interrupted(self) -> None:
        with self.connection.transaction():
            pending = self.connection.execute(
                """SELECT EXISTS(SELECT 1 FROM import_run WHERE status='running')
                       OR EXISTS(SELECT 1 FROM stage_row LIMIT 1) AS needs_cleanup"""
            ).fetchone()["needs_cleanup"]
            if pending:
                self.connection.execute("TRUNCATE stage_row")
            self.connection.execute(
                "UPDATE import_run SET status = 'interrupted', finished_at = now(), error = 'process stopped before publication' WHERE status = 'running'"
            )
            self.connection.execute(
                "UPDATE import_phase SET status='interrupted', finished_at=now(), error='process stopped before phase completed' WHERE status='running'"
            )

    def start_run(self, version: str) -> uuid.UUID:
        run_id = uuid.uuid4()
        with self.connection.transaction():
            self.connection.execute(
                "INSERT INTO import_run (id, version, status, processor_version) VALUES (%s, %s, 'running', %s)",
                (run_id, version, processor_version()),
            )
        return run_id

    def fail_run(self, run_id: uuid.UUID, error: str) -> None:
        self.connection.rollback()
        with self.connection.transaction():
            self.connection.execute("TRUNCATE stage_row")
            self.connection.execute(
                "UPDATE import_run SET status = 'failed', error = %s, finished_at = now() WHERE id = %s",
                (error[:2000], run_id),
            )
            self.connection.execute(
                "UPDATE import_phase SET status='interrupted', finished_at=now(), error='import failed before phase completed' WHERE run_id=%s AND status='running'",
                (run_id,),
            )

    def start_phase(self, run_id: uuid.UUID, locale: str | None, phase: str, started_at: str) -> int:
        if self.progress_connection is None:
            import psycopg
            from psycopg.rows import dict_row

            self.progress_connection = psycopg.connect(
                self.database_url, autocommit=True, row_factory=dict_row,
            )
        return self.progress_connection.execute(
            "INSERT INTO import_phase (run_id, locale, phase, status, started_at) VALUES (%s, %s, %s, 'running', %s) RETURNING id",
            (run_id, locale, phase, started_at),
        ).fetchone()["id"]

    def finish_phase(self, phase_id: int, status: str, duration: float,
                     rows: int | None, bytes_count: int | None, error: str | None) -> None:
        self.progress_connection.execute(
            """UPDATE import_phase SET status=%s, finished_at=clock_timestamp(), duration_seconds=%s,
               rows=%s, bytes=%s, error=%s WHERE id=%s""",
            (status, duration, rows, bytes_count, error, phase_id),
        )

    def phase_metric(self, run_id: uuid.UUID, locale: str | None, phase: str) -> PhaseMetric:
        def safe_start(started_at: str) -> int | None:
            try:
                return self.start_phase(run_id, locale, phase, started_at)
            except Exception as exc:
                emit_metric({"event": "progress_error", "operation": "start", "run_id": str(run_id),
                             "locale": locale, "phase": phase, "error": type(exc).__name__})
                return None

        def safe_finish(phase_id: int, status: str, duration: float,
                        rows: int | None, bytes_count: int | None, error: str | None) -> None:
            try:
                self.finish_phase(phase_id, status, duration, rows, bytes_count, error)
            except Exception as exc:
                emit_metric({"event": "progress_error", "operation": "finish", "run_id": str(run_id),
                             "locale": locale, "phase": phase, "error": type(exc).__name__})

        return PhaseMetric(str(run_id), locale, phase, on_start=safe_start, on_finish=safe_finish)

    def run_progress(self, run_id: uuid.UUID) -> dict | None:
        run = self.connection.execute(
            "SELECT id, version, started_at, finished_at, status, error FROM import_run WHERE id=%s", (run_id,),
        ).fetchone()
        phases = []
        if run and self.connection.execute("SELECT to_regclass('import_phase') AS name").fetchone()["name"]:
            phases = self.connection.execute(
                """SELECT id, locale, phase, status, started_at, finished_at, duration_seconds, rows, bytes, error
                   FROM import_phase WHERE run_id=%s ORDER BY id""", (run_id,),
            ).fetchall()
        self.connection.commit()
        return {"run": run, "phases": phases} if run else None

    def record_failure(self, version: str, error: str) -> None:
        with self.connection.transaction():
            self.connection.execute(
                """INSERT INTO import_run (id, version, status, finished_at, error, processor_version)
                VALUES (%s, %s, 'failed', now(), %s, %s)""",
                (uuid.uuid4(), version, error[:2000], processor_version()),
            )

    def stage_rows(self, run_id: uuid.UUID, locale: str, rows: Iterable[ManifestRow]) -> int:
        validate_locale(locale)
        count = 0
        with self.connection.transaction():
            with self.connection.cursor() as cursor:
                with cursor.copy(
                    "COPY stage_row (run_id, locale, type, key, digest, body, columns) FROM STDIN"
                ) as copy:
                    for row in rows:
                        copy.write_row(
                            (run_id, locale, row.table, row.key, row.digest,
                             json.dumps(row.body, ensure_ascii=False),
                             json.dumps(row.columns, ensure_ascii=False))
                        )
                        count += 1
        return count

    @contextmanager
    def _publication_transaction(self, run_id: uuid.UUID):
        transaction = self.connection.transaction()
        transaction.__enter__()
        try:
            yield
        except BaseException:
            transaction.__exit__(*sys.exc_info())
            raise
        else:
            with self.phase_metric(run_id, None, "commit"):
                transaction.__exit__(None, None, None)

    def publish(
        self,
        run_id: uuid.UUID,
        version: str,
        sources: dict[str, tuple[Path, ArchiveInfo, str]],
        expected_locales: set[str],
        detected_at: datetime | None = None,
        reused_locales: set[str] | None = None,
    ) -> int:
        reused_locales = reused_locales or set()
        if not expected_locales or set(sources) != expected_locales or not reused_locales <= expected_locales:
            raise ValueError("A complete capture requires every advertised language")
        for locale in expected_locales:
            validate_locale(locale)
        current_sources = self.current_sources()
        current_presence = self.current_locales_with_presence() if reused_locales else set()
        for locale in reused_locales:
            previous = current_sources.get(locale)
            if previous is None or locale not in current_presence or previous[0] != sources[locale][1]:
                raise ValueError(f"Cannot reuse a non-current archive for {locale}")
        processed_locales = expected_locales - reused_locales
        retired_locales = set(current_sources) - expected_locales
        expected = {
            (locale, table): count
            for locale, (_, info, _) in sources.items()
            if locale not in reused_locales
            for table, count in info.table_counts.items()
            if count > 0
        }
        with self.phase_metric(run_id, None, "validate"):
            actual_rows = self.connection.execute(
                "SELECT locale, type, count(*) AS count FROM stage_row WHERE run_id = %s GROUP BY locale, type",
                (run_id,),
            ).fetchall()
        actual = {(row["locale"], row["type"]): row["count"] for row in actual_rows}
        if expected != actual:
            self.connection.rollback()
            mismatches = {
                f"{locale}/{table}": {"expected": expected.get((locale, table), 0), "actual": actual.get((locale, table), 0)}
                for locale, table in expected.keys() | actual.keys()
                if expected.get((locale, table), 0) != actual.get((locale, table), 0)
            }
            raise ValueError(f"Incomplete staged capture: {mismatches}")
        for archive, info, _ in sources.values():
            if file_sha256(archive) != info.sha256:
                self.connection.rollback()
                raise ValueError(f"Archive changed before publication: {archive}")
        self.connection.commit()
        detected_at = detected_at or datetime.now(timezone.utc)
        with self._publication_transaction(run_id):
            # The capture inherits the version of the run that staged and
            # validated it, so both always agree.
            inserted = self.connection.execute(
                """INSERT INTO capture (version, detected_at, processor_version)
                SELECT %s, %s, processor_version FROM import_run WHERE id=%s RETURNING id""",
                (version, detected_at, run_id),
            ).fetchone()
            if inserted is None:
                raise ValueError(f"Unknown import run {run_id}")
            capture_id = inserted["id"]
            for locale, (archive, info, source_path) in sources.items():
                self.connection.execute(
                    """INSERT INTO capture_source
                    (capture_id, locale, source_path, archive_path, sha256, size_bytes, table_counts, schemas)
                    VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)""",
                    (capture_id, locale, source_path, str(archive), info.sha256,
                     info.size_bytes, json.dumps(info.table_counts), json.dumps(info.schemas)),
                )
            self.connection.execute(
                """CREATE TEMP TABLE pending_change (
                    locale text, type text, key text, kind text,
                    old_revision bigint, new_revision bigint, digest text
                ) ON COMMIT DROP"""
            )
            with self.phase_metric(run_id, None, "compare") as metric:
                if processed_locales:
                    self.connection.execute("ANALYZE stage_row")
                self.connection.execute("SET LOCAL work_mem = '64MB'")
                self.connection.execute(
                    """CREATE TEMP TABLE current_digest ON COMMIT DROP AS
                    SELECT p.locale, p.type, p.key, p.revision_id, r.digest
                    FROM presence p JOIN revision r ON r.id=p.revision_id
                    WHERE p.until_capture IS NULL AND p.locale=ANY(%s)""",
                    (list(processed_locales),),
                )
                self.connection.execute("CREATE UNIQUE INDEX ON current_digest(locale, type, key)")
                self.connection.execute("ANALYZE current_digest")
                added = self.connection.execute(
                    """INSERT INTO pending_change(locale,type,key,kind,old_revision,digest)
                    SELECT s.locale,s.type,s.key,
                        CASE WHEN c.key IS NOT NULL THEN 'modified'
                             WHEN old_locale.locale IS NULL THEN 'added'
                             WHEN EXISTS (SELECT 1 FROM presence history
                                          WHERE history.locale=s.locale AND history.type=s.type AND history.key=s.key)
                             THEN 'reappeared' ELSE 'added' END,
                        c.revision_id,s.digest
                    FROM stage_row s
                    LEFT JOIN current_digest c USING(locale,type,key)
                    LEFT JOIN (SELECT DISTINCT locale FROM capture_source WHERE capture_id < %s) old_locale
                      ON old_locale.locale=s.locale
                    WHERE s.run_id=%s AND (c.key IS NULL OR c.digest<>s.digest)""",
                    (capture_id, run_id),
                ).rowcount
                removed = self.connection.execute(
                    """INSERT INTO pending_change(locale,type,key,kind,old_revision,digest)
                    SELECT c.locale,c.type,c.key,'removed',c.revision_id,NULL
                    FROM current_digest c
                    LEFT JOIN stage_row s ON s.run_id=%s AND s.locale=c.locale AND s.type=c.type AND s.key=c.key
                    WHERE s.key IS NULL""",
                    (run_id,),
                ).rowcount
                if retired_locales:
                    removed += self.connection.execute(
                        """INSERT INTO pending_change(locale,type,key,kind,old_revision,digest)
                        SELECT p.locale,p.type,p.key,'removed',p.revision_id,NULL
                        FROM presence p
                        WHERE p.until_capture IS NULL AND p.locale=ANY(%s)""",
                        (list(retired_locales),),
                    ).rowcount
                metric.rows = added + removed
            with self.phase_metric(run_id, None, "revision_insert") as metric:
                metric.rows = self.connection.execute(
                    """INSERT INTO revision(locale,type,key,digest,body,columns)
                    SELECT s.locale,s.type,s.key,s.digest,s.body,s.columns
                    FROM stage_row s JOIN pending_change d
                      ON d.locale=s.locale AND d.type=s.type AND d.key=s.key AND d.digest=s.digest
                    WHERE s.run_id=%s AND d.kind IN ('added','modified','reappeared')
                    ON CONFLICT (locale,type,key,digest) DO NOTHING""",
                    (run_id,),
                ).rowcount
            # The portal migration owns this derived table. Legacy CLI databases
            # without the portal still publish normally.
            from .item_catalog import index_item_catalog
            index_item_catalog(self.connection)
            if self.connection.execute("SELECT to_regclass('definition_search') AS relation").fetchone()["relation"]:
                self.connection.execute(
                    """INSERT INTO definition_search(revision_id, locale, type, key, name)
                    SELECT r.id, r.locale, r.type, r.key,
                      COALESCE(NULLIF(r.body #>> '{displayProperties,name}', ''),
                               NULLIF(r.body ->> 'name', ''), '')
                    FROM revision r JOIN pending_change d
                      ON d.locale=r.locale AND d.type=r.type AND d.key=r.key AND d.digest=r.digest
                    WHERE d.kind IN ('added','modified','reappeared')
                    ON CONFLICT (revision_id) DO NOTHING"""
                )
            self.connection.execute(
                """UPDATE pending_change d SET new_revision=r.id FROM revision r
                WHERE d.kind IN ('added','modified','reappeared')
                  AND d.locale=r.locale AND d.type=r.type AND d.key=r.key AND d.digest=r.digest"""
            )
            self.connection.execute(
                """UPDATE presence p SET until_capture=%s FROM pending_change c
                WHERE c.old_revision=p.revision_id AND c.locale=p.locale AND c.type=p.type AND c.key=p.key
                  AND p.until_capture IS NULL""",
                (capture_id,),
            )
            self.connection.execute(
                """INSERT INTO presence (locale, type, key, revision_id, from_capture)
                SELECT locale, type, key, new_revision, %s FROM pending_change WHERE new_revision IS NOT NULL""",
                (capture_id,),
            )
            self.connection.execute(
                """INSERT INTO change_event (capture_id, locale, type, key, kind, old_revision, new_revision)
                SELECT %s, locale, type, key, kind, old_revision, new_revision FROM pending_change""",
                (capture_id,),
            )
            self.connection.execute(
                "INSERT INTO catalog_pointer (id, capture_id) VALUES (1, %s) ON CONFLICT (id) DO UPDATE SET capture_id=EXCLUDED.capture_id",
                (capture_id,),
            )
            with self.phase_metric(run_id, None, "cleanup"):
                self.connection.execute("TRUNCATE stage_row")
            self.connection.execute(
                "UPDATE capture SET published_at=clock_timestamp() WHERE id=%s", (capture_id,)
            )
            self.connection.execute(
                "UPDATE import_run SET status='published', finished_at=clock_timestamp() WHERE id=%s", (run_id,)
            )
        return capture_id

    def current_capture_id(self) -> int | None:
        row = self.connection.execute("SELECT capture_id FROM catalog_pointer WHERE id=1").fetchone()
        self.connection.commit()
        return row["capture_id"] if row else None

    def capture_processor_version(self, capture_id: int) -> str | None:
        row = self.connection.execute(
            "SELECT processor_version FROM capture WHERE id=%s", (capture_id,)
        ).fetchone()
        self.connection.commit()
        return row["processor_version"] if row else None

    def current_sources(self) -> dict[str, tuple[ArchiveInfo, Path]]:
        rows = self.connection.execute(
            """SELECT locale, archive_path, sha256, size_bytes, table_counts, schemas
            FROM capture_source
            WHERE capture_id=(SELECT capture_id FROM catalog_pointer WHERE id=1)"""
        ).fetchall()
        self.connection.commit()
        return {
            row["locale"]: (
                ArchiveInfo(row["sha256"], row["size_bytes"], row["table_counts"], row["schemas"]),
                Path(row["archive_path"]),
            )
            for row in rows
        }

    def current_locales_with_presence(self) -> set[str]:
        rows = self.connection.execute(
            """SELECT s.locale FROM capture_source s
            WHERE s.capture_id=(SELECT capture_id FROM catalog_pointer WHERE id=1)
              AND EXISTS (SELECT 1 FROM presence p
                          WHERE p.locale=s.locale AND p.until_capture IS NULL)"""
        ).fetchall()
        self.connection.commit()
        return {row["locale"] for row in rows}

    def get(self, locale: str, table: str, key: str, capture_id: int | None = None) -> dict | None:
        if capture_id is None:
            capture_id = self.current_capture_id()
        if capture_id is None:
            return None
        row = self.connection.execute(
            """SELECT r.body, r.columns, r.digest FROM presence p JOIN revision r ON r.id=p.revision_id
            WHERE p.locale=%s AND p.type=%s AND p.key=%s AND p.from_capture<=%s
              AND (p.until_capture IS NULL OR p.until_capture>%s)""",
            (locale, table, key, capture_id, capture_id),
        ).fetchone()
        self.connection.commit()
        return row

    def changes(self, capture_id: int, locale: str | None = None) -> list[dict]:
        rows = self.connection.execute(
            """SELECT locale, type, key, kind, old_revision, new_revision FROM change_event
            WHERE capture_id=%s AND (%s::text IS NULL OR locale=%s) ORDER BY locale, type, key""",
            (capture_id, locale, locale),
        ).fetchall()
        self.connection.commit()
        return rows

    def snapshots(self) -> list[dict]:
        rows = self.connection.execute(
            """SELECT c.id, c.version, c.processor_version, c.detected_at, c.published_at,
                COALESCE((SELECT array_agg(s.locale ORDER BY s.locale) FROM capture_source s
                          WHERE s.capture_id=c.id), ARRAY[]::text[]) AS locales
                FROM capture c ORDER BY c.id DESC"""
        ).fetchall()
        self.connection.commit()
        return rows

    def latest_sources(self) -> dict[str, str]:
        rows = self.connection.execute(
            """SELECT locale, source_path FROM capture_source
            WHERE capture_id=(SELECT capture_id FROM catalog_pointer WHERE id=1)"""
        ).fetchall()
        self.connection.commit()
        return {row["locale"]: row["source_path"] for row in rows}

    def capture_sources(self, capture_id: int) -> list[dict]:
        rows = self.connection.execute(
            "SELECT locale, source_path, archive_path, sha256, size_bytes, table_counts FROM capture_source WHERE capture_id=%s ORDER BY locale",
            (capture_id,),
        ).fetchall()
        self.connection.commit()
        return rows

    def latest_runs(self, limit: int = 10) -> list[dict]:
        rows = self.connection.execute(
            """SELECT id, version, processor_version, started_at, finished_at, status, error
            FROM import_run ORDER BY started_at DESC LIMIT %s""",
            (limit,),
        ).fetchall()
        self.connection.commit()
        return rows
