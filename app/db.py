from __future__ import annotations

import asyncio
import pathlib
from typing import Any

import aiosqlite


class Database:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self._conn: aiosqlite.Connection | None = None

    def _sqlite_path(self) -> str:
        if not self.database_url.startswith("sqlite:///"):
            raise ValueError("This MVP build supports only sqlite:///... DATABASE_URL")
        return self.database_url.removeprefix("sqlite:///")

    async def connect(self) -> None:
        if self._conn is not None:
            return
        path = self._sqlite_path()
        pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(path)
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.execute("PRAGMA foreign_keys=ON;")
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn is None:
            return
        await self._conn.close()
        self._conn = None

    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("DB is not initialized. Call connect() first.")
        return self._conn

    async def execute(self, query: str, params: tuple[Any, ...] = ()) -> None:
        await self.conn().execute(query, params)
        await self.conn().commit()

    async def fetchone(self, query: str, params: tuple[Any, ...] = ()) -> aiosqlite.Row | None:
        self.conn().row_factory = aiosqlite.Row
        async with self.conn().execute(query, params) as cur:
            return await cur.fetchone()

    async def fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[aiosqlite.Row]:
        self.conn().row_factory = aiosqlite.Row
        async with self.conn().execute(query, params) as cur:
            rows = await cur.fetchall()
            return list(rows)


async def apply_migrations(db: Database) -> None:
    sql_path = pathlib.Path(__file__).resolve().parent.parent / "sql" / "001_init_sqlite.sql"
    sql = sql_path.read_text(encoding="utf-8")
    # Execute as a script
    await db.conn().executescript(sql)
    await db.conn().commit()

    # Best-effort lightweight migrations for existing DBs (add columns if missing)
    async def ensure_column(table: str, column: str, ddl: str) -> None:
        async with db.conn().execute(f"PRAGMA table_info({table});") as cur:
            rows = await cur.fetchall()
            existing = {r[1] for r in rows}  # (cid, name, type, notnull, dflt_value, pk)
        if column in existing:
            return
        await db.conn().execute(f"ALTER TABLE {table} ADD COLUMN {ddl};")
        await db.conn().commit()

    await ensure_column("user_settings", "tz_offset_min", "tz_offset_min INTEGER NOT NULL DEFAULT 180")
    await ensure_column("user_settings", "push_hour_local", "push_hour_local INTEGER NOT NULL DEFAULT 9")
    await ensure_column("user_settings", "push_enabled", "push_enabled INTEGER NOT NULL DEFAULT 1")
    await ensure_column("user_settings", "last_push_date", "last_push_date TEXT")
    await ensure_column("user_settings", "horoscope_style", "horoscope_style TEXT NOT NULL DEFAULT 'absurd'")
    await ensure_column("user_settings", "regen_date_utc", "regen_date_utc TEXT")
    await ensure_column("user_settings", "regen_used", "regen_used INTEGER NOT NULL DEFAULT 0")
    await ensure_column("user_settings", "menu_message_id", "menu_message_id INTEGER")
    await ensure_column("user_settings", "last_horoscope_message_id", "last_horoscope_message_id INTEGER")
    await ensure_column("user_settings", "last_horoscope_date", "last_horoscope_date TEXT")

    # user_content_items table (safe create)
    await db.conn().executescript(
        """
        create table if not exists user_content_items (
          id integer primary key autoincrement,
          tg_user_id integer not null references users(tg_user_id) on delete cascade,
          target_date text not null,
          tone text not null,
          text text not null,
          created_at text not null default (datetime('now')),
          unique (tg_user_id, target_date, tone)
        );
        """
    )
    await db.conn().commit()

    # user_history table
    await db.conn().executescript(
        """
        create table if not exists user_history (
          tg_user_id integer not null references users(tg_user_id) on delete cascade,
          target_date text not null,
          message_text text not null,
          created_at text not null default (datetime('now')),
          primary key (tg_user_id, target_date)
        );
        """
    )
    await db.conn().commit()


async def sleep_forever() -> None:
    while True:
        await asyncio.sleep(3600)

