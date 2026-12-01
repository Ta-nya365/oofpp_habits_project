"""Five predefined habits and four weeks of sample tracking data."""

from datetime import datetime, time, timedelta
from typing import Optional

from .domain import Periodicity
from .service import HabitTracker


def seed_demo_data(tracker: HabitTracker, today=None) -> None:
    """Seed five example habits with four weeks of reproducible activity.

    The sample is generated relative to ``today`` so that it remains useful
    when the project is run on a different date. It is inserted only on the
    first application launch, not every time the database is empty.
    """

    reference_day = today or datetime.now().astimezone().date()
    current_monday = reference_day - timedelta(days=reference_day.weekday())
    first_monday = current_monday - timedelta(days=21)
    local_zone = datetime.now().astimezone().tzinfo
    created_at = datetime.combine(first_monday, time(6, 0), tzinfo=local_zone)

    daily_specs = [
        ("Read 20 pages", {4, 11, 19}),
        ("Morning walk", {2, 8, 9, 17, 24}),
        ("Drink 2 litres of water", {6, 20}),
    ]
    for task, missed_offsets in daily_specs:
        habit = tracker.create_habit(task, Periodicity.DAILY, created_at)
        for offset in range(28):
            completion_day = first_monday + timedelta(days=offset)
            if completion_day <= reference_day and offset not in missed_offsets:
                timestamp = datetime.combine(
                    completion_day, time(7 + (offset % 3), 15), tzinfo=local_zone
                )
                tracker.check_off(habit.habit_id, timestamp)

    weekly_specs = [
        ("Weekly workout", {1}),
        ("Plan meals for the week", set()),
    ]
    for task, missed_weeks in weekly_specs:
        habit = tracker.create_habit(task, Periodicity.WEEKLY, created_at)
        for week_index in range(4):
            if week_index in missed_weeks:
                continue
            week_start = first_monday + timedelta(days=week_index * 7)
            sample_day = min(week_start + timedelta(days=2), reference_day)
            if sample_day >= week_start:
                timestamp = datetime.combine(sample_day, time(18, 0), tzinfo=local_zone)
                tracker.check_off(habit.habit_id, timestamp)
