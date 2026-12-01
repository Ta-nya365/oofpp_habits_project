from datetime import date, datetime, timedelta, timezone

import pytest

from habit_tracker.domain import Habit, Periodicity, period_start


def make_habit(periodicity=Periodicity.DAILY, created=date(2026, 1, 1)):
    return Habit("Test habit", periodicity, datetime.combine(created, datetime.min.time(), tzinfo=timezone.utc))


def stamp(day, hour=8):
    return datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc).replace(hour=hour)


def test_empty_task_is_rejected():
    with pytest.raises(ValueError):
        Habit("  ", Periodicity.DAILY, stamp(date(2026, 1, 1)))


def test_invalid_periodicity_is_rejected():
    with pytest.raises(ValueError):
        Habit("Read", "monthly", stamp(date(2026, 1, 1)))


def test_check_off_records_exact_timestamp():
    habit = make_habit()
    timestamp = stamp(date(2026, 1, 2), 9)
    assert habit.check_off(timestamp) == timestamp
    assert habit.completions == [timestamp]


def test_completion_before_creation_is_rejected():
    habit = make_habit(created=date(2026, 1, 2))
    with pytest.raises(ValueError):
        habit.check_off(stamp(date(2026, 1, 1)))


def test_daily_longest_streak_counts_consecutive_dates_once():
    habit = make_habit()
    habit.check_off(stamp(date(2026, 1, 1)))
    habit.check_off(stamp(date(2026, 1, 2)))
    habit.check_off(stamp(date(2026, 1, 2), 18))
    habit.check_off(stamp(date(2026, 1, 3)))
    habit.check_off(stamp(date(2026, 1, 5)))
    assert habit.longest_streak() == 3


def test_weekly_longest_streak_uses_monday_to_sunday_periods():
    habit = make_habit(Periodicity.WEEKLY)
    for day in (date(2026, 1, 5), date(2026, 1, 9), date(2026, 1, 12), date(2026, 1, 19)):
        habit.check_off(stamp(day))
    assert habit.longest_streak() == 3


def test_daily_current_streak_carries_while_today_is_open():
    habit = make_habit()
    habit.check_off(stamp(date(2026, 1, 1)))
    habit.check_off(stamp(date(2026, 1, 2)))
    assert habit.current_streak(date(2026, 1, 3)) == 2


def test_daily_current_streak_is_zero_after_a_closed_period_was_missed():
    habit = make_habit()
    habit.check_off(stamp(date(2026, 1, 1)))
    assert habit.current_streak(date(2026, 1, 3)) == 0


def test_weekly_current_streak_carries_during_current_week():
    habit = make_habit(Periodicity.WEEKLY)
    habit.check_off(stamp(date(2026, 1, 5)))
    habit.check_off(stamp(date(2026, 1, 12)))
    assert habit.current_streak(date(2026, 1, 14)) == 2


def test_is_broken_ignores_open_daily_period():
    habit = make_habit()
    habit.check_off(stamp(date(2026, 1, 1)))
    assert habit.is_broken(date(2026, 1, 2)) is False
    assert habit.is_broken(date(2026, 1, 3)) is True


def test_is_broken_ignores_periods_before_habit_creation():
    habit = make_habit(created=date(2026, 1, 2))
    assert habit.is_broken(date(2026, 1, 2)) is False


def test_weekly_period_starts_on_monday():
    assert period_start(date(2026, 1, 7), Periodicity.WEEKLY) == date(2026, 1, 5)


def test_to_dict_from_dict_round_trip():
    habit = make_habit()
    habit.check_off(stamp(date(2026, 1, 2)))
    rebuilt = Habit.from_dict(habit.to_dict())
    assert rebuilt.task == habit.task
    assert rebuilt.periodicity == habit.periodicity
    assert rebuilt.created_at == habit.created_at
    assert rebuilt.completions == habit.completions
