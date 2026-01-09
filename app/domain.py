from __future__ import annotations

from dataclasses import dataclass
from datetime import date


ZODIAC_SIGNS_RU = [
    "Овен",
    "Телец",
    "Близнецы",
    "Рак",
    "Лев",
    "Дева",
    "Весы",
    "Скорпион",
    "Стрелец",
    "Козерог",
    "Водолей",
    "Рыбы",
]


def zodiac_from_birthday(d: date) -> str:
    m, day = d.month, d.day
    if (m == 3 and day >= 21) or (m == 4 and day <= 19):
        return "Овен"
    if (m == 4 and day >= 20) or (m == 5 and day <= 20):
        return "Телец"
    if (m == 5 and day >= 21) or (m == 6 and day <= 20):
        return "Близнецы"
    if (m == 6 and day >= 21) or (m == 7 and day <= 22):
        return "Рак"
    if (m == 7 and day >= 23) or (m == 8 and day <= 22):
        return "Лев"
    if (m == 8 and day >= 23) or (m == 9 and day <= 22):
        return "Дева"
    if (m == 9 and day >= 23) or (m == 10 and day <= 22):
        return "Весы"
    if (m == 10 and day >= 23) or (m == 11 and day <= 21):
        return "Скорпион"
    if (m == 11 and day >= 22) or (m == 12 and day <= 21):
        return "Стрелец"
    if (m == 12 and day >= 22) or (m == 1 and day <= 19):
        return "Козерог"
    if (m == 1 and day >= 20) or (m == 2 and day <= 18):
        return "Водолей"
    return "Рыбы"


@dataclass(frozen=True)
class UserProfile:
    tg_user_id: int
    birthday: date | None
    zodiac_sign: str | None
    view_mode: str  # all|mine

