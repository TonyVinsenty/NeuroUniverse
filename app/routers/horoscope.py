from __future__ import annotations

from datetime import date

from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.exceptions import TelegramBadRequest

from app.config import settings
from app.domain import ZODIAC_SIGNS_RU
from app.horoscope_render import render_full, render_line
from app.keyboards import main_menu_kb
from app.repo import Repo
from app.send_utils import send_horoscope_message, send_panel_message
from app.services import get_or_generate, resolve_user_tone


router = Router()

@router.callback_query(F.data == "horoscope:today")
async def send_horoscope(cb: CallbackQuery, repo: Repo) -> None:
    target = date.today()

    # IMPORTANT: answer callback immediately, иначе Telegram считает query "слишком старым"
    # и появляется ошибка "query is too old and response timeout expired".
    try:
        await cb.answer("Генерирую…", show_alert=False)
    except TelegramBadRequest:
        # Ignore already-answered/expired callbacks
        pass

    await repo.ensure_user(tg_user_id=cb.from_user.id, tg_chat_id=cb.message.chat.id)
    profile = await repo.get_profile(cb.from_user.id)
    extras = await repo.get_profile_extras(cb.from_user.id)
    is_premium = await repo.is_premium(cb.from_user.id) if settings.enable_premium else False

    tone = settings.default_tone

    if profile.view_mode == "mine" and profile.zodiac_sign:
        # Premium can change style and have per-user regenerated content
        tone = resolve_user_tone(is_premium=is_premium, horoscope_style=str(extras.get("horoscope_style", "absurd")))
        personal = await repo.get_user_content(cb.from_user.id, target, tone) if (settings.enable_premium and is_premium) else None
        body = personal if personal else await get_or_generate(repo, target, profile.zodiac_sign, tone)
        line = render_line(profile.zodiac_sign, body)
        msg = render_full(target, [line])
        await send_horoscope_message(
            bot=cb.bot,
            repo=repo,
            tg_user_id=cb.from_user.id,
            chat_id=cb.message.chat.id,
            target_date=target,
            message_text=msg,
        )
        # Keep panel at bottom
        await send_panel_message(
            bot=cb.bot,
            repo=repo,
            tg_user_id=cb.from_user.id,
            chat_id=cb.message.chat.id,
            text="Меню:",
            reply_markup=main_menu_kb(),
        )
        return

    lines: list[str] = []
    for sign in ZODIAC_SIGNS_RU:
        body = await get_or_generate(repo, target, sign, tone)
        lines.append(render_line(sign, body))

    msg = render_full(target, lines)
    await send_horoscope_message(
        bot=cb.bot,
        repo=repo,
        tg_user_id=cb.from_user.id,
        chat_id=cb.message.chat.id,
        target_date=target,
        message_text=msg,
    )
    await send_panel_message(
        bot=cb.bot,
        repo=repo,
        tg_user_id=cb.from_user.id,
        chat_id=cb.message.chat.id,
        text="Меню:",
        reply_markup=main_menu_kb(),
    )

