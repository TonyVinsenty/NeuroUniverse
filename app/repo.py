from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from app.db import Database
from app.domain import UserProfile


def _dt_from_iso(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        # stored as ISO string or sqlite datetime() string
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


class Repo:
    def __init__(self, db: Database):
        self.db = db

    async def ensure_user(self, tg_user_id: int, tg_chat_id: int | None) -> None:
        await self.db.execute(
            """
            insert into users (tg_user_id, tg_chat_id)
            values (?, ?)
            on conflict(tg_user_id) do update set tg_chat_id=excluded.tg_chat_id
            """,
            (tg_user_id, tg_chat_id),
        )
        await self.db.execute(
            """
            insert into user_settings (tg_user_id)
            values (?)
            on conflict(tg_user_id) do nothing
            """,
            (tg_user_id,),
        )

    async def get_profile(self, tg_user_id: int) -> UserProfile:
        row = await self.db.fetchone(
            "select tg_user_id, birthday, zodiac_sign, view_mode from user_settings where tg_user_id = ?",
            (tg_user_id,),
        )
        if row is None:
            return UserProfile(tg_user_id=tg_user_id, birthday=None, zodiac_sign=None, view_mode="all")

        bday = None
        if row["birthday"]:
            try:
                bday = date.fromisoformat(row["birthday"])
            except Exception:
                bday = None

        return UserProfile(
            tg_user_id=int(row["tg_user_id"]),
            birthday=bday,
            zodiac_sign=row["zodiac_sign"],
            view_mode=row["view_mode"] or "all",
        )

    async def get_profile_extras(self, tg_user_id: int) -> dict:
        row = await self.db.fetchone(
            """
            select tz_offset_min, push_hour_local, push_enabled, last_push_date,
                   horoscope_style, regen_date_utc, regen_used,
                   menu_message_id, last_horoscope_message_id, last_horoscope_date
            from user_settings
            where tg_user_id = ?
            """,
            (tg_user_id,),
        )
        if row is None:
            return {
                "tz_offset_min": 180,
                "push_hour_local": 9,
                "push_enabled": 1,
                "last_push_date": None,
                "horoscope_style": "absurd",
                "regen_date_utc": None,
                "regen_used": 0,
                "menu_message_id": None,
                "last_horoscope_message_id": None,
                "last_horoscope_date": None,
            }
        return {
            "tz_offset_min": int(row["tz_offset_min"] or 0),
            "push_hour_local": int(row["push_hour_local"] or 9),
            "push_enabled": int(row["push_enabled"] or 0),
            "last_push_date": row["last_push_date"],
            "horoscope_style": row["horoscope_style"] or "absurd",
            "regen_date_utc": row["regen_date_utc"],
            "regen_used": int(row["regen_used"] or 0),
            "menu_message_id": row["menu_message_id"],
            "last_horoscope_message_id": row["last_horoscope_message_id"],
            "last_horoscope_date": row["last_horoscope_date"],
        }

    async def set_birthday(self, tg_user_id: int, birthday: date, zodiac_sign: str) -> None:
        await self.db.execute(
            """
            update user_settings
            set birthday = ?, zodiac_sign = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (birthday.isoformat(), zodiac_sign, tg_user_id),
        )

    async def set_view_mode(self, tg_user_id: int, view_mode: str) -> None:
        await self.db.execute(
            """
            update user_settings
            set view_mode = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (view_mode, tg_user_id),
        )

    async def set_tz_offset_min(self, tg_user_id: int, tz_offset_min: int) -> None:
        # clamp to sane range [-12h..+14h]
        tz_offset_min = max(-12 * 60, min(14 * 60, tz_offset_min))
        await self.db.execute(
            """
            update user_settings
            set tz_offset_min = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (tz_offset_min, tg_user_id),
        )

    async def set_style(self, tg_user_id: int, horoscope_style: str) -> None:
        await self.db.execute(
            """
            update user_settings
            set horoscope_style = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (horoscope_style, tg_user_id),
        )

    async def toggle_push(self, tg_user_id: int) -> None:
        await self.db.execute(
            """
            update user_settings
            set push_enabled = case when push_enabled = 1 then 0 else 1 end,
                updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (tg_user_id,),
        )

    async def list_push_targets(self) -> list[dict]:
        rows = await self.db.fetchall(
            """
            select u.tg_user_id, u.tg_chat_id,
                   s.tz_offset_min, s.push_hour_local, s.push_enabled, s.last_push_date,
                   s.view_mode, s.zodiac_sign,
                   s.horoscope_style,
                   s.last_horoscope_message_id, s.last_horoscope_date
            from users u
            join user_settings s on s.tg_user_id = u.tg_user_id
            where u.tg_chat_id is not null
              and s.push_enabled = 1
            """
        )
        return [
            {
                "tg_user_id": int(r["tg_user_id"]),
                "tg_chat_id": int(r["tg_chat_id"]),
                "tz_offset_min": int(r["tz_offset_min"] or 0),
                "push_hour_local": int(r["push_hour_local"] or 9),
                "last_push_date": r["last_push_date"],
                "view_mode": r["view_mode"] or "all",
                "zodiac_sign": r["zodiac_sign"],
                "horoscope_style": r["horoscope_style"] or "absurd",
                "last_horoscope_message_id": r["last_horoscope_message_id"],
                "last_horoscope_date": r["last_horoscope_date"],
            }
            for r in rows
        ]

    async def set_last_push_date(self, tg_user_id: int, local_date_iso: str) -> None:
        await self.db.execute(
            """
            update user_settings
            set last_push_date = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (local_date_iso, tg_user_id),
        )

    async def set_menu_message_id(self, tg_user_id: int, message_id: int) -> None:
        await self.db.execute(
            """
            update user_settings
            set menu_message_id = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (message_id, tg_user_id),
        )

    async def set_last_horoscope_meta(self, tg_user_id: int, message_id: int, target_date: date) -> None:
        await self.db.execute(
            """
            update user_settings
            set last_horoscope_message_id = ?, last_horoscope_date = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (message_id, target_date.isoformat(), tg_user_id),
        )

    async def upsert_history(self, tg_user_id: int, target_date: date, message_text: str) -> None:
        await self.db.execute(
            """
            insert into user_history (tg_user_id, target_date, message_text)
            values (?, ?, ?)
            on conflict(tg_user_id, target_date) do update set message_text=excluded.message_text
            """,
            (tg_user_id, target_date.isoformat(), message_text),
        )

    async def list_history_dates(self, tg_user_id: int, limit: int = 30) -> list[str]:
        rows = await self.db.fetchall(
            """
            select target_date
            from user_history
            where tg_user_id = ?
            order by target_date desc
            limit ?
            """,
            (tg_user_id, limit),
        )
        return [str(r["target_date"]) for r in rows]

    async def get_history_message(self, tg_user_id: int, target_date: date) -> str | None:
        row = await self.db.fetchone(
            """
            select message_text
            from user_history
            where tg_user_id = ?
              and target_date = ?
            """,
            (tg_user_id, target_date.isoformat()),
        )
        if row is None:
            return None
        return row["message_text"]

    async def get_user_content(self, tg_user_id: int, target_date: date, tone: str) -> str | None:
        row = await self.db.fetchone(
            """
            select text
            from user_content_items
            where tg_user_id = ?
              and target_date = ?
              and tone = ?
            """,
            (tg_user_id, target_date.isoformat(), tone),
        )
        if row is None:
            return None
        return row["text"]

    async def upsert_user_content(self, tg_user_id: int, target_date: date, tone: str, text: str) -> None:
        await self.db.execute(
            """
            insert into user_content_items (tg_user_id, target_date, tone, text)
            values (?, ?, ?, ?)
            on conflict(tg_user_id, target_date, tone) do update set text=excluded.text
            """,
            (tg_user_id, target_date.isoformat(), tone, text),
        )

    async def get_regen_state_utc(self, tg_user_id: int, today_utc: date) -> tuple[str | None, int]:
        row = await self.db.fetchone(
            "select regen_date_utc, regen_used from user_settings where tg_user_id = ?",
            (tg_user_id,),
        )
        if row is None:
            return None, 0
        regen_date = row["regen_date_utc"]
        used = int(row["regen_used"] or 0)
        if regen_date != today_utc.isoformat():
            return regen_date, 0
        return regen_date, used

    async def set_regen_state_utc(self, tg_user_id: int, today_utc: date, used: int) -> None:
        await self.db.execute(
            """
            update user_settings
            set regen_date_utc = ?, regen_used = ?, updated_at = datetime('now')
            where tg_user_id = ?
            """,
            (today_utc.isoformat(), used, tg_user_id),
        )

    async def grant_premium_forever(self, tg_user_id: int) -> None:
        # Store far-future expiry for simplicity
        await self.db.execute(
            "insert into entitlements (tg_user_id, kind, expires_at) values (?, 'premium', ?)",
            (tg_user_id, "9999-12-31T00:00:00+00:00"),
        )

    async def grant_premium_days(self, tg_user_id: int, days: int) -> None:
        expires = datetime.now(tz=timezone.utc) + timedelta(days=days)
        await self.db.execute(
            "insert into entitlements (tg_user_id, kind, expires_at) values (?, 'premium', ?)",
            (tg_user_id, expires.isoformat()),
        )

    async def is_premium(self, tg_user_id: int) -> bool:
        now = datetime.now(tz=timezone.utc)
        row = await self.db.fetchone(
            """
            select 1
            from entitlements
            where tg_user_id = ?
              and kind = 'premium'
              and expires_at > ?
            limit 1
            """,
            (tg_user_id, now.isoformat()),
        )
        return row is not None

    async def upsert_content(self, target_date: date, zodiac_sign: str, tone: str, text: str) -> None:
        await self.db.execute(
            """
            insert into content_items (target_date, zodiac_sign, tone, text)
            values (?, ?, ?, ?)
            on conflict(target_date, zodiac_sign, tone) do update set text=excluded.text
            """,
            (target_date.isoformat(), zodiac_sign, tone, text),
        )

    async def get_content(self, target_date: date, zodiac_sign: str, tone: str) -> str | None:
        row = await self.db.fetchone(
            """
            select text
            from content_items
            where target_date = ?
              and zodiac_sign = ?
              and tone = ?
            """,
            (target_date.isoformat(), zodiac_sign, tone),
        )
        if row is None:
            return None
        return row["text"]

    async def delete_content_for_date(self, target_date: date, tone: str | None = None) -> int:
        """
        Deletes cached content for a date (optionally only for a specific tone).
        Returns number of deleted rows (best-effort for SQLite).
        """
        if tone:
            await self.db.execute(
                "delete from content_items where target_date = ? and tone = ?",
                (target_date.isoformat(), tone),
            )
        else:
            await self.db.execute(
                "delete from content_items where target_date = ?",
                (target_date.isoformat(),),
            )
        # SQLite rowcount isn't reliably available via our wrapper; return 0.
        return 0

