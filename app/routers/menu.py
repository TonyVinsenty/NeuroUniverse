from __future__ import annotations

from aiogram import Router, F
from aiogram.types import CallbackQuery

from app.keyboards import main_menu_kb, profile_kb
from app.repo import Repo
from app.send_utils import safe_edit_message
from app.ui import build_profile_text
from app.config import settings


router = Router()


@router.callback_query(F.data == "menu:main")
async def menu_main(cb: CallbackQuery, repo: Repo) -> None:
    await cb.answer()
    await safe_edit_message(cb.message, "Меню:", reply_markup=main_menu_kb())


@router.callback_query(F.data == "menu:profile")
async def menu_profile(cb: CallbackQuery, repo: Repo) -> None:
    profile = await repo.get_profile(cb.from_user.id)
    extras = await repo.get_profile_extras(cb.from_user.id)
    is_premium = await repo.is_premium(cb.from_user.id) if settings.enable_premium else False
    text = build_profile_text(profile, extras, enable_premium=settings.enable_premium, is_premium=is_premium)
    await cb.answer()
    await safe_edit_message(
        cb.message,
        text,
        reply_markup=profile_kb(profile.view_mode, enable_premium=settings.enable_premium),
    )

