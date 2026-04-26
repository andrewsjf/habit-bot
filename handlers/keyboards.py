from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from models import Habit


def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📋 Мои привычки", callback_data="list_habits")
    builder.button(text="➕ Добавить привычку", callback_data="add_habit")
    builder.button(text="✅ Отметить выполнение", callback_data="mark_today")
    builder.button(text="📊 Статистика", callback_data="stats")
    builder.button(text="⚙️ Настройки", callback_data="settings")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def habits_list_kb(habits: list[Habit], action: str) -> InlineKeyboardMarkup:
    """Клавиатура со списком привычек для заданного действия."""
    builder = InlineKeyboardBuilder()
    for habit in habits:
        builder.button(
            text=f"🔹 {habit.name}",
            callback_data=f"{action}:{habit.id}",
        )
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()


def back_to_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    return builder.as_markup()


def confirm_delete_kb(habit_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🗑 Да, удалить", callback_data=f"confirm_delete:{habit_id}")
    builder.button(text="❌ Отмена", callback_data="list_habits")
    builder.adjust(2)
    return builder.as_markup()


def settings_kb(reminder_enabled: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    status = "🔔 Напоминания: ВКЛ" if reminder_enabled else "🔕 Напоминания: ВЫКЛ"
    builder.button(text=status, callback_data="toggle_reminder")
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()
