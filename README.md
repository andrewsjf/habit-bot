# 🏆 HabitBot — Telegram бот для трекинга привычек

Telegram-бот для формирования полезных привычек с отслеживанием streak, статистикой и ежедневными напоминаниями.

## ✨ Возможности

- 📋 **Управление привычками** — добавление и удаление привычек
- ✅ **Ежедневная отметка** — фиксация выполнения одним нажатием
- 🔥 **Streak** — подсчёт непрерывной серии выполненных дней
- 📊 **Статистика** — процент выполнения за 30 дней, всего выполнений
- 🔔 **Напоминания** — ежедневные уведомления в настраиваемое время (UTC)
- ⚙️ **Настройки** — включение/выключение напоминаний

## 🛠 Стек

| Технология | Роль |
|---|---|
| [aiogram 3](https://docs.aiogram.dev/) | Telegram Bot Framework |
| [SQLAlchemy 2 + aiosqlite](https://docs.sqlalchemy.org/) | Async ORM + БД |
| [APScheduler](https://apscheduler.readthedocs.io/) | Планировщик напоминаний |
| [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | Конфигурация через .env |
| Python 3.12 | Язык |

## 📁 Структура проекта

```
habit_bot/
├── bot.py                  # Точка входа
├── config.py               # Конфигурация (pydantic-settings)
├── scheduler.py            # Планировщик напоминаний
├── handlers/
│   ├── handlers.py         # Обработчики команд и callback'ов
│   ├── keyboards.py        # Inline-клавиатуры
│   └── states.py           # FSM-состояния
├── database/
│   └── db.py               # Сессия БД и CRUD-операции
├── models/
│   └── models.py           # SQLAlchemy-модели
├── middlewares/
│   └── db_middleware.py    # Middleware для сессии БД
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## 🚀 Запуск

### Локально

1. Клонируй репозиторий:
   ```bash
   git clone https://github.com/your-username/habit-bot.git
   cd habit-bot
   ```

2. Создай виртуальное окружение и установи зависимости:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Создай файл `.env` на основе `.env.example`:
   ```bash
   cp .env.example .env
   # Вставь токен от @BotFather в BOT_TOKEN
   ```

4. Запусти бота:
   ```bash
   python bot.py
   ```

### Docker

```bash
cp .env.example .env
# Заполни BOT_TOKEN в .env
docker-compose up -d
```

## 🤖 Команды бота

| Команда | Описание |
|---|---|
| `/start` | Запуск бота |
| `/menu` | Открыть главное меню |

Все остальные действия — через inline-кнопки.

## 📐 Архитектурные решения

- **Async-first** — весь код асинхронный (asyncio + aiogram 3 + SQLAlchemy async)
- **FSM** — добавление привычек через машину состояний aiogram FSM
- **Soft delete** — привычки не удаляются физически (флаг `is_active`), история сохраняется
- **Middleware** — DB-сессия инжектируется через middleware, не создаётся вручную в каждом хендлере
- **pydantic-settings** — типизированная конфигурация с валидацией из `.env`

## 📝 Лицензия

MIT
