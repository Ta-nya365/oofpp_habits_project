"""SQLite persistence for habit records and completion timestamps."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .domain import Habit, Periodicity


class Database:
    """A small repository that maps SQLite rows to :class:`Habit` objects."""

    def __init__(self, path: str = "habits.db") -> None:
        self.path = str(Path(path))
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _connection(self):
        """Yield a connection and always commit/close it safely."""

        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the schema when the database does not yet exist."""

        with self._connection() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS habits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task TEXT NOT NULL CHECK(length(trim(task)) > 0),
                    periodicity TEXT NOT NULL CHECK(periodicity IN ('daily', 'weekly')),
                    created_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS completions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    habit_id INTEGER NOT NULL,
                    completed_at TEXT NOT NULL,
                    FOREIGN KEY (habit_id) REFERENCES habits(id) ON DELETE CASCADE
                )"""
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_completions_habit ON completions(habit_id)"
            )

    def add_habit(self, habit: Habit) -> int:
        """Persist a new habit and return its database ID."""

        with self._connection() as connection:
            cursor = connection.execute(
                "INSERT INTO habits(task, periodicity, created_at) VALUES (?, ?, ?)",
                (habit.task, habit.periodicity.value, habit.created_at.isoformat()),
            )
            habit_id = int(cursor.lastrowid)
            for completed_at in habit.completions:
                connection.execute(
                    "INSERT INTO completions(habit_id, completed_at) VALUES (?, ?)",
                    (habit_id, completed_at.isoformat()),
                )
        return habit_id

    def add_completion(self, habit_id: int, completed_at) -> None:
        """Persist one completion timestamp for an existing habit."""

        with self._connection() as connection:
            exists = connection.execute(
                "SELECT 1 FROM habits WHERE id = ?", (habit_id,)
            ).fetchone()
            if exists is None:
                raise KeyError("Habit not found.")
            connection.execute(
                "INSERT INTO completions(habit_id, completed_at) VALUES (?, ?)",
                (habit_id, completed_at.isoformat()),
            )

    def _to_habit(self, row: sqlite3.Row, completion_rows) -> Habit:
        return Habit(
            habit_id=int(row["id"]),
            task=row["task"],
            periodicity=Periodicity(row["periodicity"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            completions=[
                datetime.fromisoformat(item["completed_at"])
                for item in completion_rows
            ],
        )

    def get_habit(self, habit_id: int) -> Optional[Habit]:
        """Retrieve one habit and all its completion timestamps."""

        with self._connection() as connection:
            row = connection.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
            if row is None:
                return None
            completion_rows = connection.execute(
                "SELECT completed_at FROM completions WHERE habit_id = ? ORDER BY completed_at",
                (habit_id,),
            ).fetchall()
        return self._to_habit(row, completion_rows)

    def get_all_habits(self) -> List[Habit]:
        """Retrieve all habits in ID order, including their completion history."""

        with self._connection() as connection:
            rows = connection.execute("SELECT * FROM habits ORDER BY id").fetchall()
            habits = []
            for row in rows:
                completion_rows = connection.execute(
                    "SELECT completed_at FROM completions WHERE habit_id = ? ORDER BY completed_at",
                    (row["id"],),
                ).fetchall()
                habits.append(self._to_habit(row, completion_rows))
        return habits

    def delete_habit(self, habit_id: int) -> bool:
        """Delete a habit; its completions are removed by the foreign key."""

        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
            return cursor.rowcount > 0

    def count_habits(self) -> int:
        """Return the number of stored habits."""

        with self._connection() as connection:
            row = connection.execute("SELECT COUNT(*) AS total FROM habits").fetchone()
            return int(row["total"])
