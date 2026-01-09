## Deploy (VPS, Docker Compose)

Ниже — минимальный вариант для одного сервера и многих простых ботов.

### 1) Подготовить сервер (Ubuntu/Debian)

- Установить Docker Engine + Docker Compose plugin (по официальной инструкции Docker).
- Убедиться, что `docker compose version` работает.

### 2) Склонировать код

```bash
sudo mkdir -p /opt/neurouniverse
sudo chown -R $USER:$USER /opt/neurouniverse
cd /opt/neurouniverse
git clone <YOUR_REPO_URL> .
```

### 3) Создать конфиг инстанса (на сервере)

Для каждого бота создаём папку `instances/<botname>/`:

```bash
mkdir -p instances/goroscop/data
cp instances/goroscop/env.example instances/goroscop/.env
```

Отредактировать `instances/goroscop/.env`:
- `BOT_TOKEN=...`
- (опционально) `OPENROUTER_API_KEY=...`
- `OPENROUTER_MODEL=...`
- `DATABASE_URL=sqlite:///data/goroscop.sqlite3` (или другой файл)

### 4) Запуск

```bash
docker compose up -d --build
```

Логи:

```bash
docker compose logs -f goroscop-bot
docker compose logs -f goroscop-worker
```

### 5) Обновление кода

```bash
git pull
docker compose up -d --build
```
