"""Interactive command-line interface for the habit tracking application."""

from datetime import datetime
from typing import Optional

from .domain import Periodicity
from .service import HabitTracker


def _show_habits(tracker: HabitTracker) -> None:
    habits = tracker.get_all_habits()
    if not habits:
        print("No habits are currently tracked.")
        return
    print("\nID  HABIT                              PERIOD  CURRENT  LONGEST")
    print("--  --------------------------------  ------  -------  -------")
    today = datetime.now().astimezone().date()
    for habit in habits:
        print("{:<3} {:<33} {:<7} {:<8} {}".format(
            habit.habit_id,
            habit.task[:33],
            habit.periodicity.value,
            habit.current_streak(today),
            habit.longest_streak(),
        ))


def _read_habit_id(prompt: str = "Habit ID: ") -> Optional[int]:
    raw = input(prompt).strip()
    try:
        return int(raw)
    except ValueError:
        print("Please enter a whole-number habit ID.")
        return None


def _create_habit(tracker: HabitTracker) -> None:
    task = input("Habit task: ").strip()
    if not task:
        print("The task cannot be empty.")
        return
    choice = input("Periodicity (daily/weekly): ").strip().lower()
    try:
        periodicity = Periodicity(choice)
        habit = tracker.create_habit(task, periodicity)
    except ValueError as exc:
        print("Could not create habit: {}".format(exc))
        return
    print("Created '{}' with ID {}.".format(habit.task, habit.habit_id))


def _check_off(tracker: HabitTracker) -> None:
    _show_habits(tracker)
    habit_id = _read_habit_id("Check off which habit? ")
    if habit_id is None:
        return
    try:
        habit = tracker.check_off(habit_id)
    except KeyError:
        print("No habit exists with that ID.")
        return
    latest = habit.completions[-1].astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    print("Recorded '{}' at {}.".format(habit.task, latest))


def _delete_habit(tracker: HabitTracker) -> None:
    _show_habits(tracker)
    habit_id = _read_habit_id("Delete which habit? ")
    if habit_id is None:
        return
    if tracker.delete_habit(habit_id):
        print("Habit and its completion history deleted.")
    else:
        print("No habit exists with that ID.")


def _analyse(tracker: HabitTracker) -> None:
    print("\nANALYTICS")
    print("1. List all habits")
    print("2. List daily habits")
    print("3. List weekly habits")
    print("4. Longest streak across all habits")
    print("5. Longest streak for one habit")
    print("6. Habits missed most last month")
    choice = input("Choose an analysis: ").strip()

    if choice == "1":
        _show_habits(tracker)
    elif choice in ("2", "3"):
        period = Periodicity.DAILY if choice == "2" else Periodicity.WEEKLY
        habits = tracker.analyse_by_periodicity(period)
        print("{} habits:".format(period.value.title()))
        for habit in habits:
            print("- {} (ID {})".format(habit.task, habit.habit_id))
        if not habits:
            print("None found.")
    elif choice == "4":
        result = tracker.analyse_longest_overall()
        if result is None:
            print("No habits to analyse yet.")
        else:
            habit, streak = result
            print("{}: {} consecutive {} period(s).".format(
                habit.task, streak, habit.periodicity.value
            ))
    elif choice == "5":
        habit_id = _read_habit_id("Habit ID: ")
        if habit_id is None:
            return
        try:
            streak = tracker.analyse_longest_for_habit(habit_id)
            habit = tracker.get_habit(habit_id)
        except KeyError:
            print("No habit exists with that ID.")
            return
        print("{}: {} period(s).".format(habit.task, streak))
    elif choice == "6":
        results = tracker.analyse_last_month()
        print("Previous calendar month - ranked by missed-period rate")
        for rank, (habit, missed, expected) in enumerate(results, start=1):
            rate = (100.0 * missed / expected) if expected else 0.0
            print("{}. {}: {} / {} missed ({:.0f}%)".format(
                rank, habit.task, missed, expected, rate
            ))
        if not results:
            print("No habits to analyse yet.")
    else:
        print("Please choose an option from 1 to 6.")


def run_cli(tracker: HabitTracker) -> None:
    """Run the main menu until the user chooses to quit."""

    print("\nHABIT TRACKER | Local-first habit tracking")
    while True:
        print("\nMAIN MENU")
        print("1. Create a habit")
        print("2. Check off a habit")
        print("3. List habits and streaks")
        print("4. Delete a habit")
        print("5. Analyse habits")
        print("6. Quit")
        choice = input("Select an option: ").strip()

        if choice == "1":
            _create_habit(tracker)
        elif choice == "2":
            _check_off(tracker)
        elif choice == "3":
            _show_habits(tracker)
        elif choice == "4":
            _delete_habit(tracker)
        elif choice == "5":
            _analyse(tracker)
        elif choice == "6":
            print("Your data is saved locally. Goodbye!")
            break
        else:
            print("Please choose an option from 1 to 6.")
