"""Functional analytics over habit collections.

The functions in this module do not mutate habits or access the database.
They accept data, derive a result, and return it, which keeps analytics
independent from storage and presentation.
"""

from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple

from .domain import Habit, Periodicity, period_start


def all_habits(habits: List[Habit]) -> List[Habit]:
    """Return a new list containing every currently tracked habit."""

    return list(habits)


def habits_by_periodicity(habits: List[Habit], periodicity: Periodicity) -> List[Habit]:
    """Filter habits by daily or weekly periodicity without modifying input."""

    return [habit for habit in habits if habit.periodicity == periodicity]


def longest_streak_for_habit(habit: Habit) -> int:
    """Return the longest completed-period run for one habit."""

    return habit.longest_streak()


def longest_streak_overall(habits: List[Habit]) -> Optional[Tuple[Habit, int]]:
    """Return the habit and streak length with the largest run, or ``None``."""

    if not habits:
        return None
    best_habit = max(habits, key=lambda item: item.longest_streak())
    return best_habit, best_habit.longest_streak()


def missed_periods_last_month(
    habits: List[Habit], today: Optional[date] = None
) -> List[Tuple[Habit, int, int]]:
    """Return ``(habit, missed_periods, expected_periods)`` for last month.

    Daily expectations are calendar days in the previous month from the
    habit's creation date onward. Weekly expectations are Monday-Sunday
    periods that overlap the previous month and occur after habit creation.
    A period is missed when it contains no completion timestamp. Results are
    ranked by missed-period percentage (descending), then by missed count,
    so daily and weekly habits can be compared on a consistent basis.
    """

    reference_day = today or datetime.now().astimezone().date()
    first_day_this_month = reference_day.replace(day=1)
    last_day_previous_month = first_day_this_month - timedelta(days=1)
    first_day_previous_month = last_day_previous_month.replace(day=1)
    results = []

    for habit in habits:
        # For weekly habits, a completion on the first day(s) of the new
        # month can still belong to a week that overlaps the previous month.
        completed_keys = {
            period_start(item, habit.periodicity) for item in habit.completions
        }
        created_day = habit.created_at.date()
        missed = expected = 0

        if habit.periodicity == Periodicity.DAILY:
            start_day = max(first_day_previous_month, created_day)
            cursor = start_day
            while cursor <= last_day_previous_month:
                expected += 1
                if cursor not in completed_keys:
                    missed += 1
                cursor += timedelta(days=1)
        else:
            cursor = first_day_previous_month - timedelta(days=first_day_previous_month.weekday())
            while cursor <= last_day_previous_month:
                week_end = cursor + timedelta(days=6)
                overlaps_month = week_end >= first_day_previous_month and cursor <= last_day_previous_month
                exists_after_creation = week_end >= created_day
                if overlaps_month and exists_after_creation:
                    expected += 1
                    if cursor not in completed_keys:
                        missed += 1
                cursor += timedelta(days=7)

        results.append((habit, missed, expected))

    # Compare habits by the share of expected periods missed. Ranking by the
    # raw count alone would systematically disadvantage daily habits because
    # they have more opportunities to be missed than weekly habits.
    def missed_rate(result):
        _, missed, expected = result
        return (float(missed) / expected) if expected else 0.0

    return sorted(
        results,
        key=lambda result: (
            -missed_rate(result),
            -result[1],
            result[0].task.lower(),
        ),
    )
