"""Deterministic calendar with twelve 30-day months."""

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class GameDate:
    """An integer year, month and day in the game calendar."""

    year: int
    month: int
    day: int

    def __post_init__(self):
        for name in ("year", "month", "day"):
            if type(getattr(self, name)) is not int:
                raise TypeError(f"{name} must be an integer")
        if not 1 <= self.month <= 12:
            raise ValueError("month must be between 1 and 12")
        if not 1 <= self.day <= 30:
            raise ValueError("day must be between 1 and 30")

    def add_days(self, days: int) -> "GameDate":
        """Return the date displaced by an integer number of days."""
        if type(days) is not int:
            raise TypeError("days must be an integer")
        ordinal = self.year * 360 + (self.month - 1) * 30 + self.day - 1 + days
        year, day_of_year = divmod(ordinal, 360)
        month, day = divmod(day_of_year, 30)
        return GameDate(year, month + 1, day + 1)

    def add_months(self, months: int) -> "GameDate":
        """Return the date displaced by an integer number of months."""
        if type(months) is not int:
            raise TypeError("months must be an integer")
        year, month = divmod(self.year * 12 + self.month - 1 + months, 12)
        return GameDate(year, month + 1, self.day)


START_DATE = GameDate(842, 1, 1)
