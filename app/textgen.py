from __future__ import annotations

import hashlib
from datetime import date
import re

import httpx

from app.config import settings
from app.domain import ZODIAC_SIGNS_RU


def _stable_int(seed: str) -> int:
    h = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(h[:12], 16)


def _one_line(s: str) -> str:
    s = s.replace("\r", " ").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _clip(s: str, max_chars: int) -> str:
    s = _one_line(s)
    if len(s) <= max_chars:
        return s
    # Prefer ending on sentence boundary
    cut = s[:max_chars].strip()
    m = re.search(r"^(.*[.!?])\s+[^.!?]*$", cut)
    if m and m.group(1):
        return m.group(1).strip()
    # Otherwise trim to word boundary and force a period (complete thought)
    cut = cut.rstrip()
    cut = re.sub(r"[,:;—\-–\s]+$", "", cut).strip()
    if cut and cut[-1] not in ".!?":
        cut += "."
    return cut


_SIGNS_RE = "|".join(map(re.escape, sorted(ZODIAC_SIGNS_RU, key=len, reverse=True)))


def sanitize_generated_body(text: str, zodiac_sign: str, max_chars: int) -> str:
    """
    Force constraints even if provider ignores the prompt:
    - remove leading sign/date repeats
    - ensure single line
    - ensure it starts with "Сегодня" (best-effort)
    - clip without ellipsis, keep complete thought
    """
    s = _one_line(text)

    # Remove leading sign + optional separators + optional date
    s = re.sub(rf"^(?:{_SIGNS_RE})\s*(?:[—\-:]\s*)?\d{{2}}\.\d{{2}}\.\d{{4}}\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(rf"^(?:{_SIGNS_RE})\s*(?:[—\-:]\s*)", "", s, flags=re.IGNORECASE)
    # Remove "Овен, ..." pattern
    s = re.sub(rf"^(?:{re.escape(zodiac_sign)})\s*,\s*", "", s, flags=re.IGNORECASE)

    s = s.strip()
    if not s:
        s = "Сегодня всё пойдёт странно, но в итоге — к лучшему."

    # Encourage "Сегодня..." start
    if not s.lower().startswith("сегодня"):
        s = "Сегодня " + s[0].lower() + s[1:] if len(s) > 1 else "Сегодня " + s

    return _clip(s, max_chars=max_chars)


def generate_template_horoscope(target_date: date, zodiac_sign: str, tone: str, *, max_chars: int = 240) -> str:
    seed = f"{target_date.isoformat()}|{zodiac_sign}|{tone}"
    r = _stable_int(seed)

    # Short, punchy lines (we'll store ONLY the body in DB)
    openings = {
        "fun": [
            "Вселенная улыбается так, будто знает пароль от твоего Wi‑Fi.",
            "День как мем: нелепый, но почему-то точный.",
            "Звёзды подмигивают и делают вид, что всё под контролем.",
        ],
        "absurd": [
            "Реальность разболталась и пытается списать у тебя контрольную.",
            "Космос шуршит фольгой и выдаёт инструкции без подписи и печати.",
            "Судьба пришла без стука, поставила чайник и спорит сама с собой.",
        ],
        "gloomy": [
            "Тишина сегодня будет громче людей.",
            "День как мокрый асфальт: отражает, но не согревает.",
            "События идут рядом, но будто не с тобой.",
        ],
        "serious": [
            "Сегодня важна дисциплина: маленькие решения дадут заметный эффект.",
            "Сфокусируйся на одном деле и доведи его до конца.",
            "День требует ясности: меньше обещаний, больше фактов.",
        ],
    }

    bodies = {
        "fun": [
            "Осторожнее с импульсивными покупками: особенно если это третий одинаковый кактус.",
            "Попроси о помощи — и сам помоги кому-то по мелочи, это включит удачу.",
            "Вечером возможен прилив мотивации. Не пугайся: это временно, но приятно.",
        ],
        "absurd": [
            "Кто-то попытается продать тебе идею. Проверь, не шипит ли она в темноте.",
            "Если услышишь внутренний голос — уточни, он в каком часовом поясе и кто его пригласил.",
            "Случайная фраза станет знаком. Возможно, дорожным. Не превышай здравый смысл.",
        ],
        "gloomy": [
            "Не геройствуй: сегодня достаточно просто не ухудшить ситуацию.",
            "Снизь ожидания от людей — и день станет тише, но легче.",
            "Дай себе право на паузу: она экономит силы, а не тратит.",
        ],
        "serious": [
            "Распиши 3 задачи на день и закрой хотя бы две — это уже победа.",
            "Избегай многозадачности: один фокус даст выше качество.",
            "Проверяй договорённости письменно: сегодня легко перепутать детали.",
        ],
    }

    closings = {
        "fun": [
            "Талисман дня: улыбка без объяснений.",
            "Ключ дня: лёгкость. Дыши и не усложняй.",
            "Фраза дня: «Ну и ладно — зато смешно».",
        ],
        "absurd": [
            "Талисман дня: чек без покупок — как документ из параллельной кассы.",
            "Фраза дня: «Я согласен, но только если реальность подпишет акт приёма-передачи».",
            "Ключ дня: не спорь с судьбой — у неё два аккаунта, оба токсичные.",
        ],
        "gloomy": [
            "Талисман дня: тёплый чай. Простая вещь, но держит.",
            "Ключ дня: бережность к себе. Без неё всё остальное бессмысленно.",
            "Фраза дня: «Я переживу этот день» — и это правда.",
        ],
        "serious": [
            "Талисман дня: список дел. Он честнее настроения.",
            "Ключ дня: регулярность. Она сильнее вдохновения.",
            "Фраза дня: «Сделай минимум, но сделай».",
        ],
    }

    o = openings.get(tone, openings["absurd"])[r % 3]
    b = bodies.get(tone, bodies["absurd"])[(r // 3) % 3]
    c = closings.get(tone, closings["absurd"])[(r // 9) % 3]

    line = f"Сегодня {o} {b} {c}"
    return sanitize_generated_body(line, zodiac_sign=zodiac_sign, max_chars=max_chars)


async def generate_with_openrouter(
    *,
    target_date: date,
    zodiac_sign: str,
    tone: str,
    max_chars: int = 240,
    timeout_s: float = 45.0,
) -> str:
    """
    OpenRouter is OpenAI-compatible.
    Endpoint: {OPENROUTER_BASE_URL}/chat/completions
    """
    if not settings.openrouter_api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    sys = (
        "Ты — генератор коротких абсурдных гороскопов на русском.\n"
        "Стиль: сюрреализм, бытовой абсурд, чёрный юмор, пошлые намёки 18+ допустимы, мат лучше избегать.\n"
        "Запрещено: порнография/описания секса в деталях, жестокое насилие/кровь/расчленёнка, разжигание ненависти.\n"
        f"Формат: 1 строка, 1–2 предложения, максимум {max_chars} символов. Без переносов строк.\n"
        "Начни строго со слова «Сегодня». Не упоминай дату и не повторяй название знака."
    )
    user = (
        f"Дата: {target_date.isoformat()}\n"
        f"Знак: {zodiac_sign}\n"
        f"Тон: {tone}\n"
        "Сгенерируй: максимально смешной и абсурдный гороскоп-однострочник.\n\n"
        "Примеры градуса (это примеры стиля; не копируй дословно, придумай свои):\n"
        "Можно внезапно обнаружить себя живущим в коробке для обуви. День начнется со взрыва фекалий соседской бабки. Вы можете стать прекрасным майором милиции с пивным брюшком и раздвинутыми усами. Пришло время стать рыжим и усатым крабом.\n"
        "Возможно, Вам захочется стать старым дедом с пивным брюшком. Сегодня может произойти неожиданное событие, например Розенбаум нагадит вам в сумку. Не исключено, что вас отправят стажером в БДСМ-клуб \"Наруто\". Можно взять напрокат чебурек\n"
        "Возможны сюрпризы от Сатаны. Вы можете оказаться в положении бегемота, пытающегося убежать от цыган. Будьте осторожными со своими губами — они могут принять вас за сумасшедшего. Рекомендуется лечь на пол и орать – таким образом вы сохраните душевное спокойствие\n"
        "У вас появятся прекрасные возможности стать старым доном Педро Кальдерой и начать вести дневник дегустации персиков. Есть возможность стать директором завода по производству космических пылесосов \"Союз\". День хорош для участия в выставке эротических фетишей\n"
        "Возможны драки с кухонным комбайном, использование сервантов как домашних животных и т.д. Вы можете стать председателем колхоза, а также вести себя как человек с большим размером груди. Звезды советуют вам делать инъекции водки в голову на рассвете – это поможет\n"
        "Сегодня может произойти неожиданное событие – например, лопнет мочевой пузырь у Ленина. Ваши уши будут наполнены волчьими песнями. Для избежания проблем со сном желательно приобрести складной хуй или надувную свинью. Не рвитесь ни при каких обстоятельствах\n"
    )

    payload = {
        "model": settings.openrouter_model,
        "messages": [
            {"role": "system", "content": sys},
            {"role": "user", "content": user},
        ],
        "temperature": 0.9,
        "max_tokens": 140,
    }

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
    }
    if settings.openrouter_site_url:
        headers["HTTP-Referer"] = settings.openrouter_site_url
    if settings.openrouter_app_name:
        headers["X-Title"] = settings.openrouter_app_name

    url = settings.openrouter_base_url.rstrip("/") + "/chat/completions"
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        text = str(data["choices"][0]["message"]["content"]).strip()
        return sanitize_generated_body(text, zodiac_sign=zodiac_sign, max_chars=max_chars)

