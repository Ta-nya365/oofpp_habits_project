from datetime import date, datetime, timezone

from habit_tracker.analytics import (
    all_habits,
    habits_by_periodicity,
    longest_streak_for_habit,
    longest_streak_overall,
    missed_periods_last_month,
)
from habit_tracker.database import Database
from habit_tracker.domain import Periodicity
from habit_tracker.service import HabitTracker


def dt(day, hour=8):
    return datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc).replace(hour=hour)


def tracker(tmp_path):
    return HabitTracker(Database(str(tmp_path / "test.db")))


def test_create_and_retrieve_habit(tmp_path):
    app = tracker(tmp_path)
    created = app.create_habit("Read", Periodicity.DAILY, dt(date(2026, 1, 1)))
    retrieved = app.get_habit(created.habit_id)
    assert retrieved is not None
    assert retrieved.task == "Read"


def test_completion_persists_exact_timestamp(tmp_path):
    app = tracker(tmp_path)
    habit = app.create_habit("Walk", Periodicity.DAILY, dt(date(2026, 1, 1)))
    expected = dt(date(2026, 1, 2), 11)
    app.check_off(habit.habit_id, expected)
    assert app.get_habit(habit.habit_id).completions == [expected]


def test_data_survives_a_new_tracker_session(tmp_path):
    path = str(tmp_path / "persist.db")
    first = HabitTracker(Database(path))
    habit = first.create_habit("Study", Periodicity.DAILY, dt(date(2026, 1, 1)))
    first.check_off(habit.habit_id, dt(date(2026, 1, 2)))
    second = HabitTracker(Database(path))
    assert second.get_habit(habit.habit_id).completions == [dt(date(2026, 1, 2))]


def test_delete_removes_habit(tmp_path):
    app = tracker(tmp_path)
    habit = app.create_habit("Stretch", Periodicity.DAILY, dt(date(2026, 1, 1)))
    app.check_off(habit.habit_id, dt(date(2026, 1, 2)))
    assert app.delete_habit(habit.habit_id) is True
    assert app.get_habit(habit.habit_id) is None


def test_check_off_unknown_habit_raises_key_error(tmp_path):
    app = tracker(tmp_path)
    try:
        app.check_off(999)
    except KeyError:
        assert True
    else:
        assert False, "Expected KeyError for an unknown habit ID"


def test_functional_filters_and_streak_analytics(tmp_path):
    app = tracker(tmp_path)
    daily = app.create_habit("Read", Periodicity.DAILY, dt(date(2026, 1, 1)))
    weekly = app.create_habit("Workout", Periodicity.WEEKLY, dt(date(2026, 1, 1)))
    for day in (date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)):
        app.check_off(daily.habit_id, dt(day))
    for day in (date(2026, 1, 5), date(2026, 1, 12)):
        app.check_off(weekly.habit_id, dt(day))
    habits = app.get_all_habits()
    assert len(all_habits(habits)) == 2
    assert [h.task for h in habits_by_periodicity(habits, Periodicity.DAILY)] == ["Read"]
    assert longest_streak_for_habit(app.get_habit(daily.habit_id)) == 3
    best = longest_streak_overall(habits)
    assert best[0].task == "Read"
    assert best[1] == 3


def test_empty_overall_streak_returns_none():
    assert longest_streak_overall([]) is None


def test_last_month_daily_misses_are_counted(tmp_path):
    app = tracker(tmp_path)
    daily = app.create_habit("Daily practice", Periodicity.DAILY, dt(date(2026, 10, 1)))
    for day in range(1, 32):
        if day not in (4, 17):
            app.check_off(daily.habit_id, dt(date(2026, 10, day)))
    result = missed_periods_last_month(app.get_all_habits(), today=date(2026, 11, 14))
    assert result[0][1:] == (2, 31)


def test_last_month_weekly_misses_are_counted(tmp_path):
    app = tracker(tmp_path)
    weekly = app.create_habit("Weekly review", Periodicity.WEEKLY, dt(date(2026, 10, 1)))
    for day in (date(2026, 10, 2), date(2026, 10, 14), date(2026, 10, 21), date(2026, 10, 30), date(2026, 11, 1)):
        app.check_off(weekly.habit_id, dt(day))
    result = missed_periods_last_month(app.get_all_habits(), today=date(2026, 11, 14))
    assert result[0][1:] == (1, 5)


def test_demo_fixture_contains_five_habits_and_four_week_window(tmp_path):
    from habit_tracker.fixtures import seed_demo_data

    app = tracker(tmp_path)
    seed_demo_data(app, today=date(2026, 11, 14))
    habits = app.get_all_habits()
    assert len(habits) == 5
    assert sum(h.periodicity == Periodicity.DAILY for h in habits) == 3
    assert sum(h.periodicity == Periodicity.WEEKLY for h in habits) == 2
    assert all(h.completions for h in habits)
    assert min(h.created_at.date() for h in habits) == date(2026, 10, 19)


def test_last_month_ranks_by_missed_rate_across_periodicities(tmp_path):
    app = tracker(tmp_path)
    daily = app.create_habit("Daily practice", Periodicity.DAILY, dt(date(2026, 10, 1)))
    weekly = app.create_habit("Weekly review", Periodicity.WEEKLY, dt(date(2026, 10, 1)))

    # Daily: 5 missed out of 31 expected (about 16%).
    for day in range(1, 32):
        if day not in (2, 7, 12, 17, 22):
            app.check_off(daily.habit_id, dt(date(2026, 10, day)))

    # Weekly: 1 missed out of 5 expected (20%). It has fewer misses in raw
    # numbers, but a higher missed-period rate and should rank first.
    for day in (date(2026, 10, 2), date(2026, 10, 14), date(2026, 10, 21), date(2026, 10, 30), date(2026, 11, 1)):
        app.check_off(weekly.habit_id, dt(day))

    results = missed_periods_last_month(
        app.get_all_habits(), today=date(2026, 11, 14)
    )
    assert results[0][0].task == "Weekly review"
    assert results[0][1:] == (1, 5)
    assert results[1][0].task == "Daily practice"
    assert results[1][1:] == (5, 31)
