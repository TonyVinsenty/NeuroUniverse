from __future__ import annotations

from datetime import date


SIGN_EMOJI: dict[str, str] = {
    "Овен": "♈️",
    "Телец": "♉️",
    "Близнецы": "♊️",
    "Рак": "♋️",
    "Лев": "♌️",
    "Дева": "♍️",
    "Весы": "♎️",
    "Скорпион": "♏️",
    "Стрелец": "♐️",
    "Козерог": "♑️",
    "Водолей": "♒️",
    "Рыбы": "♓️",
}


def render_line(sign: str, body: str) -> str:
    emoji = SIGN_EMOJI.get(sign, "✨")
    body = body.strip().replace("\r", " ").replace("\n", " ")
    return f"{emoji}<b>{sign}</b>: {body}"


def render_full(target: date, lines: list[str]) -> str:
    header = f"Гороскоп на {target.strftime('%d.%m.%Y')}\n\n"
    msg = header + "\n\n".join(lines)
    # Telegram hard limit: 4096 chars. Keep a margin.
    if len(msg) <= 3800:
        return msg
    return msg[:3800].rstrip() + "…"

