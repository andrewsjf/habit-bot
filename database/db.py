from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from config import settings
from models import Base, Habit, HabitCompletion, User

engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def init_db() -> None:
    """Создание таблиц при старте."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ──────────────────────────────────────────────
#  Users
# ──────────────────────────────────────────────

async def get_or_create_user(session: AsyncSession, user_id: int, username: Optional[str] = None) -> User:
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(id=user_id, username=username)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user


async def get_all_users(session: AsyncSession) -> list[User]:
    result = await session.execute(select(User).where(User.reminder_enabled == True))
    return list(result.scalars().all())


async def toggle_reminder(session: AsyncSession, user_id: int) -> bool:
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user:
        user.reminder_enabled = not user.reminder_enabled
        await session.commit()
        return user.reminder_enabled
    return False


# ──────────────────────────────────────────────
#  Habits
# ──────────────────────────────────────────────

async def create_habit(
    session: AsyncSession, user_id: int, name: str, description: Optional[str] = None
) -> Habit:
    habit = Habit(user_id=user_id, name=name, description=description)
    session.add(habit)
    await session.commit()
    await session.refresh(habit)
    return habit


async def get_user_habits(session: AsyncSession, user_id: int, active_only: bool = True) -> list[Habit]:
    query = select(Habit).where(Habit.user_id == user_id)
    if active_only:
        query = query.where(Habit.is_active == True)
    query = query.order_by(Habit.created_at)
    result = await session.execute(query)
    return list(result.scalars().all())


async def get_habit_by_id(session: AsyncSession, habit_id: int, user_id: int) -> Optional[Habit]:
    result = await session.execute(
        select(Habit).where(Habit.id == habit_id, Habit.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def delete_habit(session: AsyncSession, habit_id: int, user_id: int) -> bool:
    habit = await get_habit_by_id(session, habit_id, user_id)
    if habit:
        habit.is_active = False  # soft delete
        await session.commit()
        return True
    return False


# ──────────────────────────────────────────────
#  Completions
# ──────────────────────────────────────────────

async def mark_habit_done(session: AsyncSession, habit_id: int, user_id: int) -> Optional[HabitCompletion]:
    """Отметить привычку выполненной сегодня. Повторная отметка не создаётся."""
    habit = await get_habit_by_id(session, habit_id, user_id)
    if not habit or not habit.is_active:
        return None

    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = today_start + timedelta(days=1)

    existing = await session.execute(
        select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.completed_at >= today_start,
            HabitCompletion.completed_at < today_end,
        )
    )
    if existing.scalar_one_or_none():
        return None  # уже отмечено сегодня

    completion = HabitCompletion(habit_id=habit_id)
    session.add(completion)
    await session.commit()
    await session.refresh(completion)
    return completion


async def is_completed_today(session: AsyncSession, habit_id: int) -> bool:
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = today_start + timedelta(days=1)
    result = await session.execute(
        select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.completed_at >= today_start,
            HabitCompletion.completed_at < today_end,
        )
    )
    return result.scalar_one_or_none() is not None


async def get_streak(session: AsyncSession, habit_id: int) -> int:
    """Подсчёт текущего streak (дней подряд)."""
    result = await session.execute(
        select(HabitCompletion)
        .where(HabitCompletion.habit_id == habit_id)
        .order_by(HabitCompletion.completed_at.desc())
    )
    completions = result.scalars().all()

    if not completions:
        return 0

    # Группируем по датам
    completion_dates = sorted(
        {c.completed_at.date() for c in completions}, reverse=True
    )

    streak = 0
    expected = date.today()
    for d in completion_dates:
        if d == expected:
            streak += 1
            expected -= timedelta(days=1)
        elif d == expected + timedelta(days=1):
            # вчера — нормально начать отсчёт
            streak += 1
            expected = d - timedelta(days=1)
        else:
            break
    return streak


async def get_stats(session: AsyncSession, habit_id: int) -> dict:
    """Общая статистика по привычке."""
    result = await session.execute(
        select(HabitCompletion).where(HabitCompletion.habit_id == habit_id)
    )
    completions = result.scalars().all()
    total = len(completions)
    streak = await get_streak(session, habit_id)

    # процент за последние 30 дней
    thirty_days_ago = datetime.now() - timedelta(days=30)
    recent = [c for c in completions if c.completed_at >= thirty_days_ago]
    percent = round(len(recent) / 30 * 100)

    return {"total": total, "streak": streak, "last_30_days_percent": percent}
