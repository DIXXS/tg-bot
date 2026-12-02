"""Настройки проекта. Токен и путь к БД берутся из переменных окружения"""
import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
DB_PATH: str = os.getenv("DB_PATH", "tasks.db")


def require_token() -> None:
    """Проверяет, что токен бота задан.

    Raises:
        RuntimeError: если токен пустой.
    """
    if not BOT_TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN. Добавьте его в файл .env.")
