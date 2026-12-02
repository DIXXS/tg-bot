"""Обработчики команд и кнопок Telegram-бота"""
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from database import Database, format_task_row

logger = logging.getLogger(__name__)

ASK_TITLE = 0
ASK_OWNER = 1

_pending: dict[int, dict] = {}


def _task_keyboard(task_id: int) -> InlineKeyboardMarkup:
    button = InlineKeyboardButton(
        "✅ Отметить выполненной", callback_data=f"done:{task_id}"
    )
    return InlineKeyboardMarkup([[button]])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "👋 Привет! Это *Поганец*\n"
        "Бот для ведения задач и контроля нагрузки сотрудников.\n\n"
        "Доступные команды:\n"
        "📋 /tasks — список всех задач\n"
        "➕ /add — добавить новую задачу\n"
        "⚖️ /load — нагрузка на сотрудников\n"
        "❓ /help — справка\n"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🤖 *Поганец* — твой помощник по задачам.\n\n"
        "Умею:\n"
        "📋 /tasks — показать список активных задач\n"
        "➕ /add — добавить задачу (название и исполнитель)\n"
        "⚖️ /load — нагрузка на сотрудников\n"
        "🧹 /clear — очистить историю задач\n"
        "🚫 /cancel — отменить добавление\n\n"
        "Жми /start, чтобы снова увидеть это меню.",
        parse_mode="Markdown",
    )


async def show_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    tasks = db.get_active_tasks()

    if not tasks:
        await update.message.reply_text("✅ Задач нет. Красота!")
        return

    await update.message.reply_text(f"📋 Активных задач: *{len(tasks)}*")

    for row in tasks:
        await update.message.reply_text(
            format_task_row(row),
            parse_mode="Markdown",
            reply_markup=_task_keyboard(int(row["id"])),
        )


async def show_load(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    rows = db.count_tasks_by_owner()

    if not rows:
        await update.message.reply_text("⚖️ Активных задач нет — нагружать некого.")
        return

    lines = ["⚖️ *Нагрузка на сотрудников:*", ""]
    for row in rows:
        bar = "█" * int(row["cnt"])
        lines.append(f"{bar} {row['owner']} — {int(row['cnt'])} зад.")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def add_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _pending[update.effective_chat.id] = {}
    await update.message.reply_text("🔖 Напишите *название задачи*:")
    return ASK_TITLE


async def add_get_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    chat_id = update.effective_chat.id
    title = update.message.text.strip()
    if not title:
        await update.message.reply_text("⚠️ Название не может быть пустым. Повторите:")
        return ASK_TITLE
    _pending[chat_id]["title"] = title
    await update.message.reply_text("👤 Кому назначена? *(ФИО или ник сотрудника)*")
    return ASK_OWNER


async def add_get_owner(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    chat_id = update.effective_chat.id
    owner = update.message.text.strip()
    if not owner:
        await update.message.reply_text("⚠️ Исполнитель не может быть пустым. Кто делает?")
        return ASK_OWNER

    data = _pending.get(chat_id, {})
    db: Database = context.bot_data["db"]
    task_id = db.add_task(data["title"], owner)

    _pending.pop(chat_id, None)
    await update.message.reply_text(
        f"✅ Задача *#{task_id}* добавлена:\n"
        f"📌 {data['title']}\n"
        f"👤 {owner}"
    )
    return ConversationHandler.END


async def add_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _pending.pop(update.effective_chat.id, None)
    await update.message.reply_text("🚫 Отменил добавление.")
    return ConversationHandler.END


async def task_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    parts = query.data.split(":")
    if len(parts) != 2 or parts[0] != "done":
        await query.message.reply_text("❌ Неизвестное действие.")
        return

    try:
        task_id = int(parts[1])
    except ValueError:
        await query.message.reply_text("❌ Ошибка в данных кнопки.")
        return

    db: Database = context.bot_data["db"]
    if db.mark_done(task_id):
        await query.edit_message_text(
            f"✅ Задача *#{task_id}* отмечена как выполненная.",
            parse_mode="Markdown",
        )
    else:
        await query.edit_message_text(
            f"⚠️ Задача *#{task_id}* не найдена или уже завершена.",
            parse_mode="Markdown",
        )


async def clear_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    deleted = db.clear_tasks()
    await update.message.reply_text(
        f"🧹 История задач очищена (удалено записей: {deleted})."
    )


def get_conversation_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("add", add_start)],
        states={
            ASK_TITLE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_get_title)
            ],
            ASK_OWNER: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_get_owner)
            ],
        },
        fallbacks=[CommandHandler("cancel", add_cancel)],
    )


COMMAND_HANDLERS = [
    CommandHandler("start", start),
    CommandHandler("help", help_command),
    CommandHandler("tasks", show_tasks),
    CommandHandler("load", show_load),
    CommandHandler("clear", clear_tasks),
]
