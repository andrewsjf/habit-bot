import logging

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import settings
from database.db import AsyncSessionLocal, get_all_users, get_user_habits, is_completed_today

logger = logging.getLogger(__name__)


async def send_daily_reminders(bot: Bot) -> None:
    """Отправляет напоминания пользователям, у которых есть невыполненные привычки."""
    async with AsyncSessionLocal() as session:
        users = await get_all_users(session)

    for user in users:
        try:
            async with AsyncSessionLocal() as session:
                habits = await get_user_habits(session, user.id)
                pending = []
                for habit in habits:
                    if not await is_completed_today(session, habit.id):
                        pending.append(habit.name)

            if pending:
                habit_list = "\n".join(f"  • {name}" for name in pending)
                await bot.send_message(
                    user.id,
                    f"🌅 <b>Доброе утро!</b> Не забудь отметить привычки:\n\n{habit_list}\n\n"
                    "Открой меню /menu чтобы отметить выполнение.",
                    parse_mode="HTML",
                )
        except Exception as e:
            logger.warning(f"Не удалось отправить напоминание пользователю {user.id}: {e}")


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        send_daily_reminders,
        trigger="cron",
        hour=settings.REMINDER_HOUR,
        minute=settings.REMINDER_MINUTE,
        kwargs={"bot": bot},
        id="daily_reminder",
        replace_existing=True,
    )
    return scheduler
