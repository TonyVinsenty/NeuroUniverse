from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime, timedelta, timezone

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dateutil.tz import gettz

from app.config import settings
from app.db import Database, apply_migrations, sleep_forever
from app.repo import Repo
from app.domain import ZODIAC_SIGNS_RU
from app.horoscope_render import render_full, render_line
from app.keyboards import main_menu_kb
from app.send_utils import send_horoscope_message
from app.services import get_or_generate, resolve_user_tone


logging.basicConfig(level=logging.INFO)
log = logging.getLogger("worker")


async def _send_daily_push(bot: Bot, repo: Repo) -> None:
    """
    Runs every minute:
    - for each user with push_enabled=1, checks if it's 08:00 local time
    - sends today's horoscope (all signs or one sign depending on view_mode)
    - records last_push_date to avoid duplicates
    """
    now_utc = datetime.now(tz=timezone.utc)
    targets = await repo.list_push_targets()
    tone = settings.default_tone

    for t in targets:
        offset = int(t["tz_offset_min"] or 0)
        local_now = now_utc + timedelta(minutes=offset)
        push_hour = int(t.get("push_hour_local") or 9)
        # Allow a small window in case scheduler drifts a bit.
        if not (local_now.hour == push_hour and local_now.minute in (0, 1)):
            continue

        local_date = local_now.date().isoformat()
        if t["last_push_date"] == local_date:
            continue

        target_date = local_now.date()

        try:
            if t["view_mode"] == "mine" and t["zodiac_sign"]:
                is_premium = await repo.is_premium(t["tg_user_id"]) if settings.enable_premium else False
                tone_user = resolve_user_tone(is_premium=is_premium, horoscope_style=str(t.get("horoscope_style", "absurd")))
                personal = await repo.get_user_content(t["tg_user_id"], target_date, tone_user) if (settings.enable_premium and is_premium) else None
                body = personal if personal else await get_or_generate(repo, target_date, t["zodiac_sign"], tone_user)
                lines = [render_line(t["zodiac_sign"], body)]
            else:
                lines = []
                for sign in ZODIAC_SIGNS_RU:
                    body = await get_or_generate(repo, target_date, sign, tone)
                    lines.append(render_line(sign, body))

            msg = render_full(target_date, lines)
            await send_horoscope_message(
                bot=bot,
                repo=repo,
                tg_user_id=t["tg_user_id"],
                chat_id=t["tg_chat_id"],
                target_date=target_date,
                message_text=msg,
            )
            await repo.set_last_push_date(t["tg_user_id"], local_date)
        except Exception as e:
            log.warning("push failed for user=%s: %s", t["tg_user_id"], e)


async def main() -> None:
    db = Database(settings.database_url)
    await db.connect()
    await apply_migrations(db)
    repo = Repo(db)

    bot = Bot(token=settings.bot_token)

    # Run every minute, timezones are per-user via tz_offset_min.
    scheduler = AsyncIOScheduler(timezone=gettz("UTC"))
    scheduler.add_job(_send_daily_push, CronTrigger(minute="*"), kwargs={"bot": bot, "repo": repo})
    scheduler.start()
    log.info("worker started, push job scheduled every minute (per-user 08:00 local)")

    try:
        await sleep_forever()
    finally:
        await bot.session.close()
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())

