"""Работа с SQLite: таблица задач, запросы и форматирование"""
import sqlite3
from typing import Optional

from config import DB_PATH


class Database:
    def __init__(self, db_path: str = DB_PATH) -> None:
        self.db_path = db_path
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._create_table()

    def _create_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS tasks (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                title  TEXT NOT NULL,
                owner  TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'В работе'
            )
        """
        with self._conn:
            self._conn.execute(query)

    def add_task(self, title: str, owner: str) -> int:
        query = "INSERT INTO tasks (title, owner, status) VALUES (?, ?, 'В работе')"
        with self._conn:
            cur = self._conn.execute(query, (title.strip(), owner.strip()))
        return int(cur.lastrowid)

    def get_all_tasks(self) -> list[sqlite3.Row]:
        query = "SELECT * FROM tasks ORDER BY id ASC"
        return self._conn.execute(query).fetchall()

    def get_active_tasks(self) -> list[sqlite3.Row]:
        query = "SELECT * FROM tasks WHERE status != 'Готово' ORDER BY id ASC"
        return self._conn.execute(query).fetchall()

    def get_task(self, task_id: int) -> Optional[sqlite3.Row]:
        return self._conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    def count_tasks_by_owner(self) -> list[sqlite3.Row]:
        query = """
            SELECT owner, COUNT(*) AS cnt
            FROM tasks
            WHERE status != 'Готово'
            GROUP BY owner
            ORDER BY cnt DESC
        """
        return self._conn.execute(query).fetchall()

    def mark_done(self, task_id: int) -> bool:
        query = "UPDATE tasks SET status = 'Готово' WHERE id = ?"
        with self._conn:
            cur = self._conn.execute(query, (task_id,))
        return cur.rowcount > 0

    def clear_tasks(self) -> int:
        """Удаляет все задачи и возвращает число удалённых записей."""
        with self._conn:
            cur = self._conn.execute("DELETE FROM tasks")
        return cur.rowcount

    def close(self) -> None:
        self._conn.close()


def format_task_row(row: sqlite3.Row) -> str:
    return (
        f"#{int(row['id'])}\n"
        f"📌 {str(row['title']).strip()}\n"
        f"👤 {row['owner']}\n"
        f"🎯 Статус: {row['status']}\n"
    )
