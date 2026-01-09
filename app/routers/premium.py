from __future__ import annotations

from datetime import date, datetime, timezone

from aiogram import Router, F
from aiogram.types import CallbackQuery

from app.keyboards import premium_help_kb, premium_menu_kb
from app.repo import Repo
from app.send_utils import send_horoscope_message, send_panel_message
from app.send_utils import safe_edit_message
from app.services import generate_user_override, resolve_user_tone


router = Router()


@router.callback_query(F.data == "menu:premium")
async def open_premium(cb: CallbackQuery, repo: Repo) -> None:
    is_premium = await repo.is_premium(cb.from_user.id)
    text = (
        "⭐ Premium\n\n"
        f"Статус: {'Активно' if is_premium else 'Не активно'}\n\n"
        "В Premium:\n"
        "- выбор стиля гороскопа\n"
        "- перегенерация личного гороскопа до 5 раз в день\n"
    )
    await cb.answer()
    # внутри Premium не создаём новых сообщений (чтобы не копилось) — просто редактируем панель
    await safe_edit_message(cb.message, text, reply_markup=premium_menu_kb())


@router.callback_query(F.data == "premium:help")
async def premium_help(cb: CallbackQuery) -> None:
    await cb.answer()
    await safe_edit_message(
        cb.message,
        "ℹ️ Premium справка\n\n"
        "Premium даёт:\n"
        "- стили: абсурдный, весёлый, серьёзный, мрачный, детский, романтичный, циничный\n"
        "- перегенерация личного гороскопа: 5 раз в день\n\n"
        "Важно: общий гороскоп на все знаки остаётся общий (как задумано).",
        reply_markup=premium_help_kb(),
    )


@router.callback_query(F.data == "premium:buy_month")
async def premium_buy_month(cb: CallbackQuery) -> None:
    await cb.answer("Покупка Stars пока не подключена (заглушка)", show_alert=True)


@router.callback_query(F.data == "premium:buy_forever")
async def premium_buy_forever(cb: CallbackQuery) -> None:
    await cb.answer("Покупка Stars пока не подключена (заглушка)", show_alert=True)


@router.callback_query(F.data == "premium:regen")
async def premium_regen(cb: CallbackQuery, repo: Repo) -> None:
    is_premium = await repo.is_premium(cb.from_user.id)
    if not is_premium:
        await cb.answer("Нужно Premium ⭐", show_alert=True)
        return

    profile = await repo.get_profile(cb.from_user.id)
    if not profile.zodiac_sign:
        await cb.answer("Сначала укажи дату рождения в профиле", show_alert=True)
        return

    today_utc = datetime.now(tz=timezone.utc).date()
    regen_date, used = await repo.get_regen_state_utc(cb.from_user.id, today_utc)
    if regen_date != today_utc.isoformat():
        used = 0
    if used >= 5:
        await cb.answer("Лимит на сегодня исчерпан (5/5)", show_alert=True)
        return

    extras = await repo.get_profile_extras(cb.from_user.id)
    tone = resolve_user_tone(is_premium=True, horoscope_style=str(extras.get("horoscope_style", "absurd")))

    await cb.answer("Перегенерирую…")
    # Always generate a fresh personal text and store in user_content_items
    text = await generate_user_override(
        repo=repo,
        tg_user_id=cb.from_user.id,
        target_date=date.today(),
        zodiac_sign=profile.zodiac_sign,
        tone=tone,
    )

    used += 1
    await repo.set_regen_state_utc(cb.from_user.id, today_utc, used)

    msg = f"Гороскоп на {date.today().strftime('%d.%m.%Y')}\n\n{text}"
    await send_horoscope_message(
        bot=cb.bot,
        repo=repo,
        tg_user_id=cb.from_user.id,
        chat_id=cb.message.chat.id,
        target_date=date.today(),
        message_text=msg,
    )
    # Keep premium panel at the bottom
    is_premium2 = await repo.is_premium(cb.from_user.id)
    panel = (
        "⭐ Premium\n\n"
        f"Статус: {'Активно' if is_premium2 else 'Не активно'}\n\n"
        "В Premium:\n"
        "- выбор стиля гороскопа\n"
        "- перегенерация личного гороскопа до 5 раз в день\n"
    )
    await send_panel_message(
        bot=cb.bot,
        repo=repo,
        tg_user_id=cb.from_user.id,
        chat_id=cb.message.chat.id,
        text=panel,
        reply_markup=premium_menu_kb(),
    )

