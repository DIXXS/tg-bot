"""Точка входа в бота. Запуск: python bot.py"""
import logging
import sys

try:
    from telegram.ext import Application, CallbackQueryHandler
except ModuleNotFoundError:
    print(
        "\n[!] Не установлены библиотеки Telegram.\n"
        "Выполните в папке проекта:\n"
        "  pip install -r requirements.txt\n"
    )
    sys.exit(1)

import config
from database import Database
from handlers import COMMAND_HANDLERS, get_conversation_handler, task_button

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def build_app() -> Application:
    config.require_token()

    db = Database()
    logger.info("База данных подключена: %s", db.db_path)

    application = Application.builder().token(config.BOT_TOKEN).build()
    application.bot_data["db"] = db

    for handler in COMMAND_HANDLERS:
        application.add_handler(handler)

    application.add_handler(get_conversation_handler())
    application.add_handler(CallbackQueryHandler(task_button, pattern="^done:"))

    return application


def main() -> None:
    app = build_app()
    logger.info("Бот запущен. Нажмите Ctrl+C для остановки.")
    app.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
<<<<<<< HEAD
    try:
        main()
    except RuntimeError as exc:
        print(
            f"\n[!] {exc}\n"
            "Чтобы запустить бота:\n"
            "  1) создайте файл .env (скопируйте .env.example)\n"
            "  2) впишите в него токен от @BotFather (BOT_TOKEN=...)\n"
            "  3) снова запустите: python bot.py\n"
        )
        sys.exit(1)
=======
    main()
>>>>>>> a1a1ed1fab2e2b143476e00b4cc449e3482b6ae2
