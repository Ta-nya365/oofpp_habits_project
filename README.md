# Habit Tracker - Python CLI

A local-first habit tracking backend created for **Object Oriented and Functional Programming with Python (DLBDSOOFPP01)**. It supports daily and weekly habits, exact completion timestamps, streak calculations, SQLite persistence, and functional analytics.

## Features

- Create, list, check off, and delete multiple habits.
- Support daily and weekly repetition (weeks run Monday to Sunday).
- Save each completion with its exact local timestamp.
- Calculate current and longest streaks. An open day/week is not treated as missed until it closes.
- Analyse all habits, filter by periodicity, find the longest streak overall or per habit, and review missed periods in the previous calendar month. The monthly report ranks habits by the percentage of expected periods missed, while retaining the missed/expected counts.
- Persist all records locally in SQLite; no account, server, subscription, or third-party runtime library is required.
- Start with five predefined sample habits and four weeks of example activity on the first launch.

## Requirements

- Python 3.7 or later.
- The application uses only the Python standard library at runtime.
- `pytest` is needed only to run the test suite.

## Installation and launch

1. Download or clone this project folder.
2. Open a terminal in the project directory.
3. Run `python --version` and confirm Python 3.7 or later.
4. (Optional, for tests) install the test dependency: `python -m pip install -r requirements.txt`.
5. Start the application: `python main.py`.

On its first launch, the app creates `habits.db` beside `main.py` and inserts five example habits. The database remains on the same computer between sessions. The examples can be deleted like any other habit. Do not delete `habits.db` unless you intentionally want to remove the saved data.

## Using the menu

1. **Create a habit** - enter a task description and choose `daily` or `weekly`.
2. **Check off a habit** - select its ID; the app records the current local date and time.
3. **List habits and streaks** - see IDs, periodicity, current streak, and longest streak.
4. **Delete a habit** - select its ID; the habit and its completion history are deleted.
5. **Analyse habits** - list all habits, filter daily/weekly habits, find the longest streak across all habits, find a selected habit's longest streak, or compare missed/expected periods last month.
6. **Quit** - data has already been saved to SQLite.

## Design overview

- `habit_tracker/domain.py`: `Periodicity` and `Habit`; owns validation, completion recording, streak rules, and dictionary serialization.
- `habit_tracker/database.py`: SQLite repository; maps rows and timestamps to/from domain objects.
- `habit_tracker/service.py`: `HabitTracker` facade; coordinates domain logic and persistence.
- `habit_tracker/analytics.py`: pure functions for filtering and aggregating habit data.
- `habit_tracker/cli.py`: interactive presentation layer; it calls the service rather than accessing SQLite directly.
- `habit_tracker/fixtures.py`: creates the five predefined habits with four weeks of example data.
- `tests/`: unit and integration tests.

## Streak and period rules

- Daily period: one local calendar day.
- Weekly period: Monday through Sunday (ISO week convention).
- A day/week that is still in progress is not marked broken simply because it has not yet been checked off.
- Current streak is anchored to the current period if it has been completed; otherwise it is carried from the last closed period.
- Longest streak counts distinct consecutive periods with at least one completion. Multiple check-offs in the same period count as one period for streak purposes, but every timestamp is retained in the database.
- The last-month analysis counts missed daily periods and Monday-Sunday weekly periods that overlap the previous calendar month and occur after the habit's creation. Habits are ranked by missed-period percentage (missed / expected), then by missed count, so daily and weekly habits can be compared more fairly. The report still shows both raw counts.

## Run the tests

From the project directory:

```bash
python -m pip install -r requirements.txt
python -m pytest -v
```

The tests cover validation, exact timestamp capture, daily and weekly streaks, open-period behavior, serialization, persistence across sessions, deletion, analytics, and the previous-month missed-period report.

## Data and privacy

The SQLite database is stored locally in `habits.db`. The application does not transmit habit information to a server. Back up this file if you want to preserve your data when moving computers.

## Final verification status

The project was verified in a Python 3.13.5 environment. The automated test suite reports **24 passed**. A command-line smoke test also verified first-run seeding, listing the five sample habits, opening the analytics menu, and exiting cleanly. The application targets Python 3.7 or later and uses only the Python standard library at runtime; however, a separate execution on Python 3.7 has not been performed.

Before submitting, the student should run the application on the computer used for assessment, review any tutor feedback, replace the GitHub URL placeholder in the abstract, and confirm that the public GitHub repository and final code ZIP contain identical project files.

## Public repository

Repository URL (to be replaced with the actual public URL after publishing): `https://github.com/<YOUR_GITHUB_USERNAME>/oofpp_habits_project`
