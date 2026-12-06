"""Deterministic, in-memory scheduling of game events."""

from dataclasses import dataclass
import heapq

from koa_engine.time import GameDate


@dataclass(frozen=True)
class Event:
    """An event identified by an opaque, nonblank string.

    Lower integer priorities run first; IDs are compared as exact strings.
    """

    event_id: str
    date: GameDate
    priority: int

    def __post_init__(self) -> None:
        if not isinstance(self.event_id, str):
            raise TypeError("event_id must be a string")
        if not self.event_id.strip():
            raise ValueError("event_id must be nonempty")
        if not isinstance(self.date, GameDate):
            raise TypeError("date must be a GameDate")
        if type(self.priority) is not int:
            raise TypeError("priority must be an integer")


class EventQueue:
    """Schedule events at or after the current date, delivering each ID once.

    Popping advances the current date, even when no events are due. An ID is
    reserved for the lifetime of the queue, including after it is delivered.
    """

    def __init__(self, current_date: GameDate) -> None:
        if not isinstance(current_date, GameDate):
            raise TypeError("current_date must be a GameDate")
        self._current_date = current_date
        self._events = []
        self._ids = set()

    @property
    def current_date(self) -> GameDate:
        return self._current_date

    def schedule(self, event: Event) -> None:
        """Add an event, rejecting past dates and previously used IDs."""
        if not isinstance(event, Event):
            raise TypeError("event must be an Event")
        if event.date < self._current_date:
            raise ValueError("event date is in the past")
        if event.event_id in self._ids:
            raise ValueError("duplicate event ID")
        heapq.heappush(self._events, (event.date, event.priority, event.event_id, event))
        self._ids.add(event.event_id)

    def pop_due(self, date: GameDate) -> list[Event]:
        """Advance to date and return all events due by then, in order."""
        if not isinstance(date, GameDate):
            raise TypeError("date must be a GameDate")
        if date < self._current_date:
            raise ValueError("date cannot move backwards")
        self._current_date = date
        due = []
        while self._events and self._events[0][0] <= date:
            due.append(heapq.heappop(self._events)[3])
        return due
