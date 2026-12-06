"""Deterministic in-memory monthly fixture simulation.

Policies receive the immutable world and the clock at the start of a month,
then supply events dated within that month. Policies must themselves be
 deterministic and free of external side effects for reproducible runs.
Events are historical observations; they do not modify the fixture.
"""

from dataclasses import dataclass

from koa_engine.events import Event
from koa_engine.worldclock import advance_clock, initial_clock
from koa_engine.worldhistory import WorldHistory
from koa_engine.worldstate import WorldState, prototype_world


@dataclass(frozen=True)
class MonthlyRecord:
    """Events supplied for one turn, including turns without events."""

    events: tuple[Event, ...]

    def __post_init__(self):
        object.__setattr__(self, "events", tuple(self.events))


class WorldSimulation:
    """A world-scoped prototype; callers authorize each versioned advance."""

    def __init__(self, world_id, policy, world=None):
        if not callable(policy):
            raise TypeError("policy must be callable")
        if world is None:
            world = prototype_world()
        if type(world) is not WorldState:
            raise TypeError("world must be a WorldState")
        self._history = WorldHistory(world_id)
        self._world = world
        self._clock = initial_clock()
        self._policy = policy
        self._months = ()

    @property
    def world(self):
        return self._world

    @property
    def clock(self):
        return self._clock

    @property
    def records(self):
        return self._history.records

    @property
    def months(self):
        return self._months

    def advance(self, expected_version):
        """Apply one policy batch atomically and return the resulting clock."""
        next_clock = advance_clock(self._clock, expected_version)
        events = tuple(self._policy(self._world, self._clock))
        return self._commit(next_clock, events)

    def _commit(self, next_clock, events):
        # Stage against the existing history, so a bad event cannot publish a
        # partial batch or advance the clock.
        staged = WorldHistory(self._history.world_id)
        for record in self._history.records:
            staged.record(record.event, staged.version)
        for event in events:
            if type(event) is not Event:
                raise TypeError("policy must supply Event instances")
            if not self._clock.date <= event.date < next_clock.date:
                raise ValueError("event date must lie within the current month")
            staged.record(event, staged.version)
        self._history = staged
        self._clock = next_clock
        self._months += (MonthlyRecord(events),)
        return self._clock

    def replay_events(self, version=None):
        """Replay the history's event-versioned prefix."""
        return self._history.replay(version)

    @classmethod
    def replay(cls, world_id, world, months):
        """Rebuild a simulation from ordered monthly records without a policy."""
        simulation = cls(world_id, lambda _world, _clock: (), world)
        for month in months:
            if type(month) is not MonthlyRecord:
                raise TypeError("months must contain MonthlyRecord instances")
            next_clock = advance_clock(simulation.clock, simulation.clock.version)
            simulation._commit(next_clock, month.events)
        return simulation


__all__ = ["MonthlyRecord", "WorldSimulation"]
