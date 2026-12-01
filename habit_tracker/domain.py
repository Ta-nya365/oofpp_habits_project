"""This module contains the main rules and functions used to manage habits.

It focuses on how habits work, without dealing with the database
or the command-line interface. This also makes it easier to test
the different functions.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class Periodicity(str, Enum):
    """The supported repetition periods for a habit."""

    DAILY = "daily"
    WEEKLY = "weekly"


def _as_date(value: Union[date, datetime]) -> date:
    """Return the calendar date represented by a date or datetime."""

    return value.date() if isinstance(value, datetime) else value


def period_start(value: Union[date, datetime], periodicity: Periodicity) -> date:
    """Return the first calendar day of the period containing ``value``.

    Daily periods start on the date itself. Weekly periods start on Monday,
    following the ISO weekday convention.
    """

    day = _as_date(value)
    if periodicity == Periodicity.DAILY:
        return day
    return day - timedelta(days=day.weekday())


def _completed_periods(completions: List[datetime], periodicity: Periodicity,
                       today: Optional[date] = None) -> set:
    """Build a unique set of completed period keys, ignoring future dates."""

    keys = set()
    for completed_at in completions:
        completed_day = completed_at.date()
        if today is None or completed_day <= today:
            keys.add(period_start(completed_day, periodicity))
    return keys


def _consecutive_streak(keys: set, periodicity: Periodicity) -> int:
    """Calculate the longest streak from a set of daily/weekly period keys."""

    if not keys:
        return 0
    step = timedelta(days=1 if periodicity == Periodicity.DAILY else 7)
    ordered = sorted(keys)
    longest = current = 1
    previous = ordered[0]
    for key in ordered[1:]:
        if key - previous == step:
            current += 1
        else:
            current = 1
        longest = max(longest, current)
        previous = key
    return longest


@dataclass
class Habit:
    """A recurring task and its recorded completion timestamps."""

    task: str
    periodicity: Periodicity
    created_at: datetime
    completions: List[datetime] = field(default_factory=list)
    habit_id: Optional[int] = None

    def __post_init__(self) -> None:
        self.task = self.task.strip()
        if not self.task:
            raise ValueError("A habit task cannot be empty.")
        if not isinstance(self.periodicity, Periodicity):
            try:
                self.periodicity = Periodicity(str(self.periodicity).lower())
            except ValueError as exc:
                raise ValueError("Periodicity must be 'daily' or 'weekly'.") from exc
        if not isinstance(self.created_at, datetime):
            raise TypeError("created_at must be a datetime instance.")
        self.completions = sorted(self.completions)

    def check_off(self, when: Optional[datetime] = None) -> datetime:
        """Record a completion and return its exact timestamp.

        The default timestamp is the local, timezone-aware current time.
        Historical timestamps are accepted for fixture loading and data import,
        but a completion dated before the habit was created is rejected.
        """

        timestamp = when or datetime.now().astimezone()
        if timestamp.date() < self.created_at.date():
            raise ValueError("A habit cannot be completed before it was created.")
        self.completions.append(timestamp)
        self.completions.sort()
        return timestamp

    def is_broken(self, today: Optional[Union[date, datetime]] = None) -> bool:
        """Return whether the most recently closed period was missed.

        The current day/week is still open and is therefore not considered
        broken merely because it has not yet been checked off. A newly created
        habit is not marked broken for periods that pre-date its creation.
        """

        current_day = _as_date(today or datetime.now().astimezone())
        current_period = period_start(current_day, self.periodicity)
        step = timedelta(days=1 if self.periodicity == Periodicity.DAILY else 7)
        last_closed_period = current_period - step
        created_period = period_start(self.created_at, self.periodicity)
        if last_closed_period < created_period:
            return False
        completed = _completed_periods(self.completions, self.periodicity, current_day)
        return last_closed_period not in completed

    def current_streak(self, today: Optional[Union[date, datetime]] = None) -> int:
        """Return the active run of completed periods, excluding an open one.

        If the current period has already been completed, it anchors the
        streak. Otherwise, the streak is carried forward from the last closed
        period while the current period is still in progress.
        """

        current_day = _as_date(today or datetime.now().astimezone())
        this_period = period_start(current_day, self.periodicity)
        step = timedelta(days=1 if self.periodicity == Periodicity.DAILY else 7)
        completed = _completed_periods(self.completions, self.periodicity, current_day)
        anchor = this_period if this_period in completed else this_period - step
        if anchor < period_start(self.created_at, self.periodicity) or anchor not in completed:
            return 0
        count = 0
        cursor = anchor
        while cursor in completed:
            count += 1
            cursor -= step
        return count

    def longest_streak(self) -> int:
        """Return the longest run of consecutive completed periods."""

        return _consecutive_streak(
            _completed_periods(self.completions, self.periodicity), self.periodicity
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize this habit to a JSON-compatible dictionary."""

        return {
            "habit_id": self.habit_id,
            "task": self.task,
            "periodicity": self.periodicity.value,
            "created_at": self.created_at.isoformat(),
            "completions": [item.isoformat() for item in self.completions],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Habit":
        """Rebuild a habit from the dictionary produced by :meth:`to_dict`."""

        return cls(
            habit_id=data.get("habit_id"),
            task=data["task"],
            periodicity=Periodicity(data["periodicity"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            completions=[datetime.fromisoformat(value) for value in data.get("completions", [])],
        )
