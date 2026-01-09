from __future__ import annotations

from datetime import date

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from app.config import settings
from app.keyboards import main_menu_kb
from app.repo import Repo
from app.send_utils import send_panel_message


router = Router()


@router.message(CommandStart())
async def start(message: Message, repo: Repo) -> None:
    await repo.ensure_user(tg_user_id=message.from_user.id, tg_chat_id=message.chat.id)
    panel_text = (
        "Привет! Я выдаю ежедневные гороскопы. Буду присылать их каждый день в 09:00 МСК "
        "(настроить часовой пояс можно в Профиле)\n\n"
        "Нажми кнопку ниже — покажу гороскоп на сегодня."
    )

    # Show ONLY the welcome panel (no horoscope on /start)
    await send_panel_message(
        bot=message.bot,
        repo=repo,
        tg_user_id=message.from_user.id,
        chat_id=message.chat.id,
        text=panel_text,
        reply_markup=main_menu_kb(),
    )
