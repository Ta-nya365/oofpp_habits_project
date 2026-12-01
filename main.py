"""Start the local command-line habit tracker."""

from pathlib import Path

from habit_tracker.cli import run_cli
from habit_tracker.database import Database
from habit_tracker.fixtures import seed_demo_data
from habit_tracker.service import HabitTracker


def main() -> None:
    """Initialize local storage, seed first-run examples, and launch the CLI."""

    database_path = Path(__file__).with_name("habits.db")
    first_launch = not database_path.exists()
    tracker = HabitTracker(Database(str(database_path)))
    if first_launch:
        seed_demo_data(tracker)
        print("Five sample habits with four weeks of example data have been added.")
    run_cli(tracker)


if __name__ == "__main__":
    main()
