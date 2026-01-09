## Goroscop — MVP “нейро-абсурд” Telegram-бот (SQLite + OpenRouter)

В этом варианте **Docker не нужен**: база — это файл SQLite в папке `data/`.

Что умеет MVP:
- кнопка **«Показать гороскоп на сегодня»**
- профиль: ввод даты рождения → знак зодиака
- режим выдачи: **весь гороскоп** или **только мой знак**
- отдельный `worker`, который:
  - делает авто-рассылку **в 08:00 по локальному времени пользователя**
- генерация текста:
  - если задан `OPENROUTER_API_KEY` — генерим через OpenRouter
  - если ключа нет/ошибка — работаем на детерминированных шаблонах

### 0) Нужен Python
Поставь **Python 3.11+** (галочка “Add python.exe to PATH”).

### 1) Создать бота в Telegram
`@BotFather` → `/newbot` → получи токен.

### 2) Создать `.env`
1) Скопируй `example.env` → `.env`
2) Заполни:
- `BOT_TOKEN=...`
- (опционально) `OPENROUTER_API_KEY=...`
- `OPENROUTER_MODEL=...` (пример: `openai/gpt-4.1-mini`)

### 3) Установить зависимости
В PowerShell в папке проекта:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4) Запуск
Открой 2 окна PowerShell (в обоих активируй venv) и запусти:

Окно 1 (бот):

```powershell
python -m app.bot
```

Окно 2 (воркер генерации):

```powershell
python -m app.worker
```

## Запуск на сервере / много ботов на одном сервере (Docker Compose)

Для продакшена (и особенно если ботов будет много) удобнее запускать через Docker Compose:
- **один общий код**
- **каждый бот — своя папка `instances/<botname>/`**
  - свой токен (`BOT_TOKEN`)
  - своя SQLite (`./instances/<botname>/data/`)
  - своя модель OpenRouter (`OPENROUTER_MODEL`)

### 1) Подготовить конфиг инстанса

Шаблоны лежат тут:
- `instances/goroscop/env.example` (пример под этот бот)
- `instances/template/env.example` (для новых ботов)

Скопируй `env.example` → `.env` в нужной папке инстанса:

```powershell
Copy-Item .\instances\goroscop\env.example .\instances\goroscop\.env
```

Заполни `BOT_TOKEN` (и при желании `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`).

### 2) Запуск контейнеров

Из корня проекта:

```powershell
docker compose up -d --build
```

Логи:

```powershell
docker compose logs -f goroscop-bot
docker compose logs -f goroscop-worker
```

### 3) Добавить нового бота

- Скопировать `instances/template/` → `instances/<newname>/`, сделать `.env`
- В `compose.yaml` добавить два сервиса по аналогии: `<newname>-bot` и `<newname>-worker`

### 5) Проверка
В Telegram:
- `/start`
- кнопка “Показать гороскоп на сегодня”
- “Профиль” → дата рождения → режим “весь/мой знак”
- “Профиль” → часовой пояс (UTC±) → включить/выключить рассылку 08:00

### Полезные дешёвые модели в OpenRouter (обычно)
Смотри актуальные цены/доступность в каталоге OpenRouter, но типовые “дёшево и нормально”:
- `openai/gpt-4.1-mini` (платная, обычно недорогая)
- `openai/gpt-4o-mini`
- `google/gemini-1.5-flash`
- `anthropic/claude-3.5-haiku`

### Почему Cursor ругается на prompt/messages (важное)
Ошибка вида **“Input required: specify 'prompt' or 'messages'”** обычно означает, что клиент (Cursor)
отправляет запрос **не в формате OpenAI Chat Completions** или вообще пустой payload.

Чтобы Cursor работал с OpenRouter:
- модель должна быть указана как **точный OpenRouter model id** (например `openai/gpt-4.1-mini`, а не “chatgpt 4.1-mini”)
- проверь, что в Cursor выбран режим **OpenAI-compatible / Chat Completions** (не “Responses API”)
- если есть переключатель streaming — попробуй временно отключить streaming для проверки

### Быстрый тест премиума (без оплат)
В `.env` укажи `ADMIN_USER_ID` (см. `@userinfobot`), перезапусти, затем в чате бота:
- `/admin_grant_premium 30`
- `/admin_regen` (перегенерить сегодня, чтобы увидеть новый стиль сразу)

