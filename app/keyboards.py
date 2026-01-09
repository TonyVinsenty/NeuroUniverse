from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📅 Показать гороскоп на сегодня", callback_data="horoscope:today"),
            ],
            [
                InlineKeyboardButton(text="🗂 Архив", callback_data="menu:archive"),
            ],
            [
                InlineKeyboardButton(text="👤 Профиль", callback_data="menu:profile"),
            ],
        ]
    )


def tz_select_kb(current_offset_min: int) -> InlineKeyboardMarkup:
    # UTC offsets from -12..+14 hours
    buttons: list[InlineKeyboardButton] = []
    for h in range(-12, 15):
        off_min = h * 60
        label = f"UTC{h:+d}"
        if off_min == current_offset_min:
            label += " ✅"
        buttons.append(InlineKeyboardButton(text=label, callback_data=f"tz:set:{off_min}"))

    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for b in buttons:
        row.append(b)
        if len(row) == 5:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:profile")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def style_select_kb(current_style: str) -> InlineKeyboardMarkup:
    styles = [
        ("absurd", "Абсурд"),
        ("fun", "Весёлый"),
        ("serious", "Серьёзный"),
        ("gloomy", "Мрачный"),
        ("kids", "Детский"),
        ("romantic", "Романтичный"),
        ("cynical", "Циничный"),
    ]
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for key, title in styles:
        label = f"{title}" + (" ✅" if key == current_style else "")
        row.append(InlineKeyboardButton(text=label, callback_data=f"style:set:{key}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:profile")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def premium_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="ℹ️ Справка", callback_data="premium:help")],
            [InlineKeyboardButton(text="🔁 Перегенерировать мой гороскоп (5/день)", callback_data="premium:regen")],
            [InlineKeyboardButton(text="⭐ Купить за 49 ⭐ / месяц", callback_data="premium:buy_month")],
            [InlineKeyboardButton(text="⭐ Купить за 299 ⭐ / навсегда", callback_data="premium:buy_forever")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:profile")],
        ]
    )


def premium_help_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад в Premium", callback_data="menu:premium")],
            [InlineKeyboardButton(text="⬅️ Назад в Профиль", callback_data="menu:profile")],
        ]
    )


def horoscope_result_kb(*, show_regen: bool, regen_left: int) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text="📅 Показать гороскоп на сегодня", callback_data="horoscope:today")],
    ]
    if show_regen:
        rows.append([InlineKeyboardButton(text=f"🔁 Перегенерировать (осталось {regen_left}/5)", callback_data="premium:regen")])
    rows.append([InlineKeyboardButton(text="👤 Профиль", callback_data="menu:profile")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def profile_kb(view_mode: str, *, enable_premium: bool) -> InlineKeyboardMarkup:
    all_label = "Показывать: весь гороскоп" + (" ✅" if view_mode == "all" else "")
    mine_label = "Показывать: только мой знак" + (" ✅" if view_mode == "mine" else "")

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✍️ Ввести дату рождения", callback_data="profile:set_bday")],
            [InlineKeyboardButton(text="⏰ Часовой пояс", callback_data="profile:tz")],
            [InlineKeyboardButton(text="🔔 Рассылка в 09:00: включить/выключить", callback_data="profile:toggle_push")],
            *(
                [
                    [InlineKeyboardButton(text="🎭 Стиль гороскопа", callback_data="profile:style")],
                    [InlineKeyboardButton(text="⭐ Premium", callback_data="menu:premium")],
                ]
                if enable_premium
                else []
            ),
            [InlineKeyboardButton(text=all_label, callback_data="profile:view:all")],
            [InlineKeyboardButton(text=mine_label, callback_data="profile:view:mine")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
        ]
    )

