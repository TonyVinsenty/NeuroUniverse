from __future__ import annotations

from datetime import date

from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from app.keyboards import main_menu_kb
from app.repo import Repo
from app.send_utils import safe_edit_message, send_horoscope_message, send_panel_message


router = Router()


def archive_kb(dates: list[str]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for d in dates:
        # display DD.MM.YYYY, callback ISO
        try:
            dd = date.fromisoformat(d).strftime("%d.%m.%Y")
        except Exception:
            dd = d
        row.append(InlineKeyboardButton(text=dd, callback_data=f"archive:date:{d}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.callback_query(F.data == "menu:archive")
async def open_archive(cb: CallbackQuery, repo: Repo) -> None:
    dates = await repo.list_history_dates(cb.from_user.id, limit=30)
    await cb.answer()
    if not dates:
        await safe_edit_message(cb.message, "Архив пуст. Сначала получи гороскоп.", reply_markup=main_menu_kb())
        return
    await safe_edit_message(cb.message, "Архив (даты, когда ты получал гороскоп):", reply_markup=archive_kb(dates))


@router.callback_query(F.data.startswith("archive:date:"))
async def send_from_archive(cb: CallbackQuery, repo: Repo) -> None:
    d = cb.data.split("archive:date:", 1)[1]
    try:
        target = date.fromisoformat(d)
    except Exception:
        await cb.answer("Неверная дата", show_alert=True)
        return

    msg = await repo.get_history_message(cb.from_user.id, target)
    if not msg:
        await cb.answer("Не нашёл запись", show_alert=True)
        return

    await cb.answer("Восстановлено")
    await send_horoscope_message(
        bot=cb.bot,
        repo=repo,
        tg_user_id=cb.from_user.id,
        chat_id=cb.message.chat.id,
        target_date=target,
        message_text=msg,
    )

    # After sending a restored horoscope, re-send archive panel to keep it at the bottom.
    dates = await repo.list_history_dates(cb.from_user.id, limit=30)
    await send_panel_message(
        bot=cb.bot,
        repo=repo,
        tg_user_id=cb.from_user.id,
        chat_id=cb.message.chat.id,
        text="Архив (даты, когда ты получал гороскоп):",
        reply_markup=archive_kb(dates) if dates else main_menu_kb(),
    )

