from __future__ import annotations

from datetime import date

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.config import settings
from app.repo import Repo
from app.services import ensure_content_for_dates


router = Router()


@router.message(Command("admin_grant_premium"))
async def admin_grant_premium(message: Message, repo: Repo) -> None:
    if not settings.admin_user_id or message.from_user.id != settings.admin_user_id:
        await message.answer("Недостаточно прав.")
        return

    parts = (message.text or "").split()
    days = 30
    if len(parts) >= 2:
        try:
            days = int(parts[1])
        except Exception:
            days = 30

    await repo.ensure_user(tg_user_id=message.from_user.id, tg_chat_id=message.chat.id)
    await repo.grant_premium_days(message.from_user.id, days)
    await message.answer(f"Выдал premium на {days} дней (для тебя).")


@router.message(Command("admin_grant_premium_forever"))
async def admin_grant_premium_forever(message: Message, repo: Repo) -> None:
    if not settings.admin_user_id or message.from_user.id != settings.admin_user_id:
        await message.answer("Недостаточно прав.")
        return
    await repo.ensure_user(tg_user_id=message.from_user.id, tg_chat_id=message.chat.id)
    await repo.grant_premium_forever(message.from_user.id)
    await message.answer("Выдал premium навсегда (для тебя).")


@router.message(Command("admin_regen"))
async def admin_regen(message: Message, repo: Repo) -> None:
    """
    Usage:
      /admin_regen           -> regen today (default tone)
      /admin_regen 2026-01-09 -> regen specific date (default tone)
    """
    if not settings.admin_user_id or message.from_user.id != settings.admin_user_id:
        await message.answer("Недостаточно прав.")
        return

    parts = (message.text or "").split()
    target = date.today()
    if len(parts) >= 2:
        try:
            target = date.fromisoformat(parts[1])
        except Exception:
            await message.answer("Формат даты: YYYY-MM-DD (например 2026-01-09)")
            return

    tone = settings.default_tone
    await message.answer(f"Ок, очищаю кэш и перегенерирую {target.isoformat()}…")
    await repo.delete_content_for_date(target, tone=tone)
    await ensure_content_for_dates(repo, [target], [tone])
    await message.answer("Готово. Нажми в боте «Сегодня» (или соответствующую дату).")

