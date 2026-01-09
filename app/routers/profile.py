from __future__ import annotations

from datetime import date

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from dateutil import parser as date_parser

from app.domain import zodiac_from_birthday
from app.keyboards import profile_kb, tz_select_kb, style_select_kb
from app.repo import Repo
from app.send_utils import safe_edit_message
from app.send_utils import send_panel_message
from app.ui import build_profile_text
from app.config import settings


router = Router()


class ProfileStates(StatesGroup):
    waiting_birthday = State()


async def _build_profile_panel(repo: Repo, tg_user_id: int) -> tuple[str, object]:
    profile = await repo.get_profile(tg_user_id)
    extras = await repo.get_profile_extras(tg_user_id)
    is_premium = await repo.is_premium(tg_user_id) if settings.enable_premium else False
    text = build_profile_text(profile, extras, enable_premium=settings.enable_premium, is_premium=is_premium)
    kb = profile_kb(profile.view_mode, enable_premium=settings.enable_premium)
    return text, kb
async def _show_profile(cb: CallbackQuery, repo: Repo) -> None:
    profile = await repo.get_profile(cb.from_user.id)
    extras = await repo.get_profile_extras(cb.from_user.id)
    is_premium = await repo.is_premium(cb.from_user.id) if settings.enable_premium else False
    text = build_profile_text(profile, extras, enable_premium=settings.enable_premium, is_premium=is_premium)
    await safe_edit_message(
        cb.message,
        text,
        reply_markup=profile_kb(profile.view_mode, enable_premium=settings.enable_premium),
    )



@router.callback_query(F.data == "profile:set_bday")
async def ask_bday(cb: CallbackQuery, state: FSMContext, repo: Repo) -> None:
    await state.set_state(ProfileStates.waiting_birthday)
    await cb.message.answer("Введи дату рождения (например, <code>31.12.2000</code>).", parse_mode="HTML")
    await cb.answer()
    # Put the Profile panel back to bottom
    text, kb = await _build_profile_panel(repo, cb.from_user.id)
    await send_panel_message(
        bot=cb.bot,
        repo=repo,
        tg_user_id=cb.from_user.id,
        chat_id=cb.message.chat.id,
        text=text,
        reply_markup=kb,
    )


@router.message(ProfileStates.waiting_birthday)
async def set_bday(message: Message, state: FSMContext, repo: Repo) -> None:
    raw = (message.text or "").strip()
    try:
        dt = date_parser.parse(raw, dayfirst=True).date()
        if dt.year < 1900 or dt > date.today():
            raise ValueError("out of range")
    except Exception:
        await message.answer("Не понял дату. Пример: <code>31.12.2000</code>", parse_mode="HTML")
        # Restore profile panel to bottom after user's message
        text, kb = await _build_profile_panel(repo, message.from_user.id)
        await send_panel_message(
            bot=message.bot,
            repo=repo,
            tg_user_id=message.from_user.id,
            chat_id=message.chat.id,
            text=text,
            reply_markup=kb,
        )
        return

    sign = zodiac_from_birthday(dt)
    await repo.set_birthday(message.from_user.id, dt, sign)
    await state.clear()
    await message.answer(f"Сохранил! Твой знак: <b>{sign}</b>.", parse_mode="HTML")
    # Restore profile panel to bottom after user's message
    text, kb = await _build_profile_panel(repo, message.from_user.id)
    await send_panel_message(
        bot=message.bot,
        repo=repo,
        tg_user_id=message.from_user.id,
        chat_id=message.chat.id,
        text=text,
        reply_markup=kb,
    )

@router.callback_query(F.data == "profile:tz")
async def open_tz(cb: CallbackQuery, repo: Repo) -> None:
    extras = await repo.get_profile_extras(cb.from_user.id)
    await cb.answer()
    await safe_edit_message(
        cb.message,
        "Выбери свой часовой пояс (UTC). Это нужно для рассылки в 09:00 по твоему времени.",
        reply_markup=tz_select_kb(int(extras["tz_offset_min"])),
    )


@router.callback_query(F.data.startswith("tz:set:"))
async def set_tz(cb: CallbackQuery, repo: Repo) -> None:
    try:
        off_min = int(cb.data.split("tz:set:", 1)[1])
    except Exception:
        await cb.answer("Не понял", show_alert=True)
        return
    await repo.set_tz_offset_min(cb.from_user.id, off_min)
    await cb.answer("Сохранено")
    await _show_profile(cb, repo)


@router.callback_query(F.data.startswith("profile:view:"))
async def set_view_mode(cb: CallbackQuery, repo: Repo) -> None:
    mode = cb.data.split("profile:view:", 1)[1]
    if mode not in {"all", "mine"}:
        await cb.answer("Неизвестный режим", show_alert=True)
        return

    await repo.set_view_mode(cb.from_user.id, mode)
    await cb.answer("Готово")
    await _show_profile(cb, repo)


@router.callback_query(F.data == "profile:toggle_push")
async def toggle_push(cb: CallbackQuery, repo: Repo) -> None:
    await repo.toggle_push(cb.from_user.id)
    await cb.answer("Готово")
    await _show_profile(cb, repo)


@router.callback_query(F.data == "profile:style")
async def open_style(cb: CallbackQuery, repo: Repo) -> None:
    if not settings.enable_premium:
        await cb.answer("Premium отключён", show_alert=True)
        return
    is_premium = await repo.is_premium(cb.from_user.id)
    extras = await repo.get_profile_extras(cb.from_user.id)
    current_style = extras.get("horoscope_style", "absurd")
    if not is_premium:
        await cb.answer("Стиль доступен только в Premium ⭐", show_alert=True)
        return
    await cb.answer()
    await safe_edit_message(cb.message, "Выбери стиль гороскопа:", reply_markup=style_select_kb(current_style))


@router.callback_query(F.data.startswith("style:set:"))
async def set_style(cb: CallbackQuery, repo: Repo) -> None:
    style = cb.data.split("style:set:", 1)[1]
    allowed = {"absurd", "fun", "serious", "gloomy", "kids", "romantic", "cynical"}
    if style not in allowed:
        await cb.answer("Неизвестный стиль", show_alert=True)
        return
    if not settings.enable_premium:
        await cb.answer("Premium отключён", show_alert=True)
        return
    is_premium = await repo.is_premium(cb.from_user.id)
    if not is_premium:
        await cb.answer("Стиль доступен только в Premium ⭐", show_alert=True)
        return
    await repo.set_style(cb.from_user.id, style)
    await cb.answer("Сохранено")
    await _show_profile(cb, repo)

