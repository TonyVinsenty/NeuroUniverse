from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import settings
from app.db import Database, apply_migrations
from app.repo import Repo
from app.routers import admin, archive, horoscope, menu, premium, profile, start


logging.basicConfig(level=logging.INFO)


async def main() -> None:
    db = Database(settings.database_url)
    await db.connect()
    await apply_migrations(db)

    repo = Repo(db)

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())
    dp["repo"] = repo

    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(profile.router)
    dp.include_router(horoscope.router)
    dp.include_router(archive.router)
    if settings.enable_premium:
        dp.include_router(premium.router)
    dp.include_router(admin.router)

    try:
        await dp.start_polling(bot)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())

