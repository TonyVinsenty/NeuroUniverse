from __future__ import annotations

from datetime import date

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest

from app.repo import Repo


async def safe_delete_message(bot: Bot, chat_id: int, message_id: int) -> None:
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
    except TelegramBadRequest:
        # message already deleted / can't be deleted / etc.
        pass
    except Exception:
        pass


async def safe_edit_message(message, text: str, reply_markup=None) -> None:
    """
    Best-effort edit, avoids crashes on 'message is not modified' etc.
    """
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest:
        pass
    except Exception:
        pass


async def send_panel_message(
    *,
    bot: Bot,
    repo: Repo,
    tg_user_id: int,
    chat_id: int,
    text: str,
    reply_markup,
) -> int:
    """
    Keeps exactly ONE panel message per user, and makes it the latest message (bottom of chat):
    deletes previous panel (if any) and sends a new one, storing menu_message_id.
    """
    extras = await repo.get_profile_extras(tg_user_id)
    old_id = extras.get("menu_message_id")

    # Send new panel first (so user never sees it "disappear"), then delete old one.
    sent = await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup)
    await repo.set_menu_message_id(tg_user_id, sent.message_id)

    if old_id and int(old_id) != sent.message_id:
        await safe_delete_message(bot, chat_id, int(old_id))

    return sent.message_id


async def send_horoscope_message(
    *,
    bot: Bot,
    repo: Repo,
    tg_user_id: int,
    chat_id: int,
    target_date: date,
    message_text: str,
) -> None:
    """
    Sends horoscope as a separate message (no menu keyboard),
    deletes previous horoscope message ONLY for the same date (to avoid duplicates),
    and stores the message in user_history for Archive.
    """
    extras = await repo.get_profile_extras(tg_user_id)
    last_msg_id = extras.get("last_horoscope_message_id")
    last_date = extras.get("last_horoscope_date")

    if last_msg_id and last_date == target_date.isoformat():
        try:
            await safe_delete_message(bot, chat_id, int(last_msg_id))
        except Exception:
            pass

    sent = await bot.send_message(chat_id=chat_id, text=message_text, parse_mode="HTML")
    await repo.set_last_horoscope_meta(tg_user_id, sent.message_id, target_date)
    await repo.upsert_history(tg_user_id, target_date, message_text)

