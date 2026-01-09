from __future__ import annotations

from app.domain import UserProfile


STYLE_MAP: dict[str, str] = {
    "absurd": "Абсурд",
    "fun": "Весёлый",
    "serious": "Серьёзный",
    "gloomy": "Мрачный",
    "kids": "Детский",
    "romantic": "Романтичный",
    "cynical": "Циничный",
}


def format_utc_offset(tz_offset_min: int) -> str:
    tz_h = tz_offset_min // 60
    tz_m = abs(tz_offset_min % 60)
    return f"UTC{tz_h:+d}" + (f":{tz_m:02d}" if tz_m else "")


def build_profile_text(profile: UserProfile, extras: dict, *, enable_premium: bool, is_premium: bool) -> str:
    bday = profile.birthday.isoformat() if profile.birthday else "не указана"
    sign = profile.zodiac_sign or "не определён"
    mode = "весь гороскоп" if profile.view_mode == "all" else "только мой знак"

    tz_min = int(extras.get("tz_offset_min", 180))
    tz_str = format_utc_offset(tz_min)

    push = "включена ✅" if int(extras.get("push_enabled", 1)) == 1 else "выключена ❌"
    style_key = str(extras.get("horoscope_style", "absurd"))
    style_title = STYLE_MAP.get(style_key, style_key)
    prem = "Активно ⭐" if is_premium else "Не активно"

    header = "Профиль\n\n"
    if enable_premium:
        header += f"Premium: {prem}\n"

    return (
        header
        + f"Дата рождения: {bday}\n"
        + f"Знак: {sign}\n"
        + f"Режим: {mode}\n"
        + f"Часовой пояс: {tz_str}\n"
        + f"Рассылка 09:00: {push}\n"
        + f"Текущий стиль гороскопа: {style_title}"
    )

