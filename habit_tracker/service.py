"""Application service coordinating the domain model and SQLite repository."""

from datetime import datetime
from typing import List, Optional

from .analytics import (
    all_habits,
    habits_by_periodicity,
    longest_streak_for_habit,
    longest_streak_overall,
    missed_periods_last_month,
)
from .database import Database
from .domain import Habit, Periodicity


class HabitTracker:
    """Use-case facade used by the CLI; the CLI never talks to SQLite directly."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def create_habit(self, task: str, periodicity: Periodicity,
                     created_at: Optional[datetime] = None) -> Habit:
        """Validate and persist a new habit."""

        habit = Habit(
            task=task,
            periodicity=periodicity,
            created_at=created_at or datetime.now().astimezone(),
        )
        habit.habit_id = self.database.add_habit(habit)
        return habit

    def delete_habit(self, habit_id: int) -> bool:
        """Delete a habit by its ID."""

        return self.database.delete_habit(habit_id)

    def get_habit(self, habit_id: int) -> Optional[Habit]:
        """Retrieve one habit by ID."""

        return self.database.get_habit(habit_id)

    def get_all_habits(self) -> List[Habit]:
        """Retrieve all currently tracked habits."""

        return self.database.get_all_habits()

    def check_off(self, habit_id: int, when: Optional[datetime] = None) -> Habit:
        """Record a timestamp and return the refreshed habit."""

        habit = self.get_habit(habit_id)
        if habit is None:
            raise KeyError("Habit not found.")
        timestamp = when or datetime.now().astimezone()
        habit.check_off(timestamp)
        self.database.add_completion(habit_id, timestamp)
        refreshed = self.get_habit(habit_id)
        if refreshed is None:  # Defensive guard against an unexpected deletion.
            raise RuntimeError("Habit disappeared after its completion was saved.")
        return refreshed

    def analyse_all_habits(self) -> List[Habit]:
        """Functional analytics: return all current habits."""

        return all_habits(self.get_all_habits())

    def analyse_by_periodicity(self, periodicity: Periodicity) -> List[Habit]:
        """Functional analytics: filter habits by repetition period."""

        return habits_by_periodicity(self.get_all_habits(), periodicity)

    def analyse_longest_overall(self):
        """Functional analytics: identify the strongest streak overall."""

        return longest_streak_overall(self.get_all_habits())

    def analyse_longest_for_habit(self, habit_id: int) -> int:
        """Functional analytics: return one habit's longest streak."""

        habit = self.get_habit(habit_id)
        if habit is None:
            raise KeyError("Habit not found.")
        return longest_streak_for_habit(habit)

    def analyse_last_month(self, today=None):
        """Additional functional analytics for missed periods last month."""

        return missed_periods_last_month(self.get_all_habits(), today=today)
