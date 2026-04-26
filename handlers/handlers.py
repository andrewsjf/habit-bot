from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.db import (
    AsyncSessionLocal,
    create_habit,
    delete_habit,
    get_habit_by_id,
    get_or_create_user,
    get_stats,
    get_user_habits,
    is_completed_today,
    mark_habit_done,
    toggle_reminder,
)

from .keyboards import (
    back_to_menu_kb,
    confirm_delete_kb,
    habits_list_kb,
    main_menu_kb,
    settings_kb,
)
from .states import AddHabitStates

router = Router()

WELCOME_TEXT = (
    "👋 Привет! Я <b>HabitBot</b> — твой личный трекер привычек.\n\n"
    "Я помогу тебе:\n"
    "• 📋 Вести список привычек\n"
    "• ✅ Отмечать выполнение каждый день\n"
    "• 🔥 Следить за streak'ом (серией дней)\n"
    "• 📊 Смотреть статистику\n"
    "• 🔔 Получать ежедневные напоминания\n\n"
    "Выбери действие:"
)


# ──────────────────────────────────────────────
#  /start
# ──────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    async with AsyncSessionLocal() as session:
        await get_or_create_user(session, message.from_user.id, message.from_user.username)
    await message.answer(WELCOME_TEXT, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.message(Command("menu"))
async def cmd_menu(message: Message) -> None:
    await message.answer("🏠 Главное меню:", reply_markup=main_menu_kb())


@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("🏠 Главное меню:", reply_markup=main_menu_kb())
    await callback.answer()


# ──────────────────────────────────────────────
#  Список привычек
# ──────────────────────────────────────────────

@router.callback_query(F.data == "list_habits")
async def cb_list_habits(callback: CallbackQuery) -> None:
    async with AsyncSessionLocal() as session:
        habits = await get_user_habits(session, callback.from_user.id)

    if not habits:
        await callback.message.edit_text(
            "У тебя пока нет привычек. Добавь первую! 🌱",
            reply_markup=back_to_menu_kb(),
        )
    else:
        lines = ["<b>📋 Твои привычки:</b>\n"]
        for i, h in enumerate(habits, 1):
            lines.append(f"{i}. {h.name}" + (f"\n   <i>{h.description}</i>" if h.description else ""))
        await callback.message.edit_text(
            "\n".join(lines),
            reply_markup=habits_list_kb(habits, "habit_detail"),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("habit_detail:"))
async def cb_habit_detail(callback: CallbackQuery) -> None:
    habit_id = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        habit = await get_habit_by_id(session, habit_id, callback.from_user.id)
        if not habit:
            await callback.answer("Привычка не найдена.", show_alert=True)
            return
        stats = await get_stats(session, habit_id)
        done_today = await is_completed_today(session, habit_id)

    streak_emoji = "🔥" if stats["streak"] > 0 else "💤"
    done_str = "✅ Выполнено сегодня" if done_today else "⬜ Ещё не отмечено"

    text = (
        f"<b>{habit.name}</b>\n"
        + (f"<i>{habit.description}</i>\n" if habit.description else "")
        + f"\n{done_str}\n"
        f"{streak_emoji} Streak: <b>{stats['streak']}</b> дн.\n"
        f"📅 За 30 дней: <b>{stats['last_30_days_percent']}%</b>\n"
        f"🏆 Всего выполнений: <b>{stats['total']}</b>"
    )

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    if not done_today:
        builder.button(text="✅ Отметить сегодня", callback_data=f"mark:{habit_id}")
    builder.button(text="🗑 Удалить", callback_data=f"delete:{habit_id}")
    builder.button(text="◀️ Назад", callback_data="list_habits")
    builder.adjust(1)

    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()


# ──────────────────────────────────────────────
#  Добавление привычки (FSM)
# ──────────────────────────────────────────────

@router.callback_query(F.data == "add_habit")
async def cb_add_habit(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddHabitStates.waiting_for_name)
    await callback.message.edit_text(
        "✏️ Введи <b>название</b> новой привычки:\n\n"
        "<i>(например: Читать 30 минут, Зарядка, Пить воду)</i>",
        parse_mode="HTML",
        reply_markup=back_to_menu_kb(),
    )
    await callback.answer()


@router.message(AddHabitStates.waiting_for_name)
async def process_habit_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if len(name) > 128:
        await message.answer("❗ Название слишком длинное (макс. 128 символов). Попробуй ещё раз.")
        return
    await state.update_data(habit_name=name)
    await state.set_state(AddHabitStates.waiting_for_description)
    await message.answer(
        f"Отлично! Привычка: <b>{name}</b>\n\n"
        "Добавь описание (или отправь /skip чтобы пропустить):",
        parse_mode="HTML",
    )


@router.message(AddHabitStates.waiting_for_description, Command("skip"))
@router.message(AddHabitStates.waiting_for_description, F.text)
async def process_habit_description(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    description = None if message.text == "/skip" else message.text.strip()
    if description and len(description) > 256:
        await message.answer("❗ Описание слишком длинное (макс. 256 символов). Попробуй ещё раз.")
        return

    async with AsyncSessionLocal() as session:
        habit = await create_habit(session, message.from_user.id, data["habit_name"], description)

    await state.clear()
    await message.answer(
        f"🎉 Привычка <b>{habit.name}</b> добавлена!\n"
        "Возвращайся каждый день, чтобы отмечать выполнение. 💪",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


# ──────────────────────────────────────────────
#  Отметка выполнения
# ──────────────────────────────────────────────

@router.callback_query(F.data == "mark_today")
async def cb_mark_today(callback: CallbackQuery) -> None:
    async with AsyncSessionLocal() as session:
        habits = await get_user_habits(session, callback.from_user.id)

    if not habits:
        await callback.answer("Сначала добавь привычки! 🌱", show_alert=True)
        return

    await callback.message.edit_text(
        "✅ Какую привычку отметить выполненной?",
        reply_markup=habits_list_kb(habits, "mark"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("mark:"))
async def cb_mark_habit(callback: CallbackQuery) -> None:
    habit_id = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        completion = await mark_habit_done(session, habit_id, callback.from_user.id)
        if completion is None:
            await callback.answer("Уже отмечено сегодня! ✅", show_alert=True)
            return
        streak = (await get_stats(session, habit_id))["streak"]

    streak_msg = f"🔥 Streak: {streak} дн.!" if streak > 1 else "Отличное начало! 💪"
    await callback.answer(f"Выполнено! {streak_msg}", show_alert=True)

    # обновляем список
    async with AsyncSessionLocal() as session:
        habits = await get_user_habits(session, callback.from_user.id)
    await callback.message.edit_text(
        "✅ Какую привычку отметить выполненной?",
        reply_markup=habits_list_kb(habits, "mark"),
    )


# ──────────────────────────────────────────────
#  Статистика
# ──────────────────────────────────────────────

@router.callback_query(F.data == "stats")
async def cb_stats(callback: CallbackQuery) -> None:
    async with AsyncSessionLocal() as session:
        habits = await get_user_habits(session, callback.from_user.id)
        if not habits:
            await callback.message.edit_text(
                "Нет активных привычек для статистики.",
                reply_markup=back_to_menu_kb(),
            )
            await callback.answer()
            return

        lines = ["<b>📊 Статистика твоих привычек:</b>\n"]
        for habit in habits:
            stats = await get_stats(session, habit.id)
            done = await is_completed_today(session, habit.id)
            today_mark = "✅" if done else "⬜"
            streak_emoji = "🔥" if stats["streak"] > 1 else "·"
            lines.append(
                f"{today_mark} <b>{habit.name}</b>\n"
                f"   {streak_emoji} Streak: {stats['streak']} дн. | "
                f"30 дней: {stats['last_30_days_percent']}% | "
                f"Всего: {stats['total']}"
            )

    await callback.message.edit_text(
        "\n\n".join(lines), reply_markup=back_to_menu_kb(), parse_mode="HTML"
    )
    await callback.answer()


# ──────────────────────────────────────────────
#  Удаление привычки
# ──────────────────────────────────────────────

@router.callback_query(F.data.startswith("delete:"))
async def cb_delete_habit(callback: CallbackQuery) -> None:
    habit_id = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        habit = await get_habit_by_id(session, habit_id, callback.from_user.id)
    if not habit:
        await callback.answer("Привычка не найдена.", show_alert=True)
        return
    await callback.message.edit_text(
        f"🗑 Удалить привычку <b>{habit.name}</b>?\n\n"
        "Все данные о выполнении будут потеряны.",
        reply_markup=confirm_delete_kb(habit_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_delete:"))
async def cb_confirm_delete(callback: CallbackQuery) -> None:
    habit_id = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        deleted = await delete_habit(session, habit_id, callback.from_user.id)
    if deleted:
        await callback.message.edit_text("✅ Привычка удалена.", reply_markup=main_menu_kb())
    else:
        await callback.answer("Не удалось удалить.", show_alert=True)
    await callback.answer()


# ──────────────────────────────────────────────
#  Настройки
# ──────────────────────────────────────────────

@router.callback_query(F.data == "settings")
async def cb_settings(callback: CallbackQuery) -> None:
    async with AsyncSessionLocal() as session:
        from database.db import get_or_create_user
        user = await get_or_create_user(session, callback.from_user.id)

    await callback.message.edit_text(
        "⚙️ <b>Настройки</b>",
        reply_markup=settings_kb(user.reminder_enabled),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "toggle_reminder")
async def cb_toggle_reminder(callback: CallbackQuery) -> None:
    async with AsyncSessionLocal() as session:
        enabled = await toggle_reminder(session, callback.from_user.id)
    status = "включены 🔔" if enabled else "выключены 🔕"
    await callback.answer(f"Напоминания {status}", show_alert=True)
    async with AsyncSessionLocal() as session:
        user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_reply_markup(reply_markup=settings_kb(user.reminder_enabled))
