"""In-memory, world-scoped history of supplied events.

Versions are consecutive record counts starting at zero. Replay returns the
recorded events; interpreting them or changing world state is outside this
prototype. This module provides no durable storage or event generation.
"""

from dataclasses import dataclass

from koa_engine.events import Event


def _world_id(value):
    if not isinstance(value, str):
        raise TypeError("world_id must be a string")
    if not value.strip():
        raise ValueError("world_id must be nonempty")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("world_id must be valid UTF-8") from exc


def _version(value):
    if type(value) is not int:
        raise TypeError("version must be an integer")
    if value < 0:
        raise ValueError("version must be nonnegative")


@dataclass(frozen=True)
class HistoryRecord:
    """One event at its world-scoped, one-based history version."""

    world_id: str
    version: int
    event: Event

    def __post_init__(self):
        _world_id(self.world_id)
        _version(self.version)
        if self.version == 0:
            raise ValueError("record version must be positive")
        if type(self.event) is not Event:
            raise TypeError("event must be an Event")


class WorldHistory:
    """Append events in chronological order and replay a versioned prefix."""

    def __init__(self, world_id: str):
        _world_id(world_id)
        self._world_id = world_id
        self._records = []
        self._ids = set()

    @property
    def world_id(self):
        return self._world_id

    @property
    def version(self):
        return len(self._records)

    @property
    def records(self):
        return tuple(self._records)

    def record(self, event: Event, expected_version: int) -> HistoryRecord:
        """Append exactly one event if the caller's version is current."""
        _version(expected_version)
        if expected_version != self.version:
            raise ValueError("history version mismatch")
        if type(event) is not Event:
            raise TypeError("event must be an Event")
        if event.event_id in self._ids:
            raise ValueError("duplicate event ID")
        if self._records and event.date < self._records[-1].event.date:
            raise ValueError("event date precedes history")
        record = HistoryRecord(self.world_id, self.version + 1, event)
        self._records.append(record)
        self._ids.add(event.event_id)
        return record

    def replay(self, version: int | None = None) -> tuple[Event, ...]:
        """Return events through version, inclusive; default to current version."""
        if version is None:
            version = self.version
        _version(version)
        if version > self.version:
            raise ValueError("version exceeds history")
        return tuple(record.event for record in self._records[:version])
