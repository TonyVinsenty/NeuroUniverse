from __future__ import annotations

from datetime import date, timedelta

from app.config import settings
from app.domain import ZODIAC_SIGNS_RU
from app.repo import Repo
from app.textgen import generate_template_horoscope, generate_with_openrouter, sanitize_generated_body

PER_SIGN_MAX_CHARS = 240


def mvp_bootstrap_dates(today: date) -> list[date]:
    return [today - timedelta(days=1), today, today + timedelta(days=1)]


def mvp_daily_dates(today: date) -> list[date]:
    return [today + timedelta(days=1)]


async def get_or_generate(repo: Repo, target_date: date, zodiac_sign: str, tone: str) -> str:
    existing = await repo.get_content(target_date, zodiac_sign, tone)
    if existing is not None:
        cleaned = sanitize_generated_body(existing, zodiac_sign=zodiac_sign, max_chars=PER_SIGN_MAX_CHARS)
        if cleaned != existing:
            await repo.upsert_content(target_date, zodiac_sign, tone, cleaned)
        return cleaned

    if settings.openrouter_api_key:
        try:
            text = await generate_with_openrouter(
                target_date=target_date,
                zodiac_sign=zodiac_sign,
                tone=tone,
                max_chars=PER_SIGN_MAX_CHARS,
            )
        except Exception:
            text = generate_template_horoscope(target_date, zodiac_sign, tone, max_chars=PER_SIGN_MAX_CHARS)
    else:
        text = generate_template_horoscope(target_date, zodiac_sign, tone, max_chars=PER_SIGN_MAX_CHARS)

    await repo.upsert_content(target_date, zodiac_sign, tone, text)
    return text


def resolve_user_tone(*, is_premium: bool, horoscope_style: str) -> str:
    if not is_premium:
        return settings.default_tone
    allowed = {"absurd", "fun", "serious", "gloomy", "kids", "romantic", "cynical"}
    return horoscope_style if horoscope_style in allowed else settings.default_tone


async def generate_user_override(
    *,
    repo: Repo,
    tg_user_id: int,
    target_date: date,
    zodiac_sign: str,
    tone: str,
) -> str:
    """
    Generates a fresh personal horoscope line and stores it in user_content_items.
    Returns formatted line (emoji+bold sign + body) is handled by caller; here we return body only.
    """
    # Force generate via provider if available; otherwise templates.
    if settings.openrouter_api_key:
        try:
            body = await generate_with_openrouter(
                target_date=target_date,
                zodiac_sign=zodiac_sign,
                tone=tone,
                max_chars=PER_SIGN_MAX_CHARS,
            )
        except Exception:
            body = generate_template_horoscope(target_date, zodiac_sign, tone, max_chars=PER_SIGN_MAX_CHARS)
    else:
        body = generate_template_horoscope(target_date, zodiac_sign, tone, max_chars=PER_SIGN_MAX_CHARS)

    body = sanitize_generated_body(body, zodiac_sign=zodiac_sign, max_chars=PER_SIGN_MAX_CHARS)
    await repo.upsert_user_content(tg_user_id, target_date, tone, body)
    return body


async def ensure_content_for_dates(repo: Repo, dates: list[date], tones: list[str]) -> None:
    for d in dates:
        for sign in ZODIAC_SIGNS_RU:
            for tone in tones:
                _ = await get_or_generate(repo, d, sign, tone)

