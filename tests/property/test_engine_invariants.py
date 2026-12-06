"""Seed-reproducible property checks over the published engine interfaces."""
from hypothesis import given, settings, strategies as st

from koa_engine.events import Event, EventQueue
from koa_engine.time import GameDate
from koa_engine.worldautonomy import AutonomousWorld

CHECK = settings(max_examples=100, derandomize=True, database=None, deadline=None)


@CHECK
@given(st.integers(-10000, 10000), st.integers(1, 12), st.integers(1, 30), st.integers(-360000, 360000))
def test_calendar_reversible(year, month, day, offset):
    date = GameDate(year, month, day)
    assert date.add_days(offset).add_days(-offset) == date


@CHECK
@given(st.lists(st.tuples(st.integers(0, 60), st.integers(-5, 5)), max_size=30))
def test_event_order_and_no_redelivery(items):
    start = GameDate(842, 1, 1)
    events = [Event(str(i), start.add_days(d), p) for i, (d, p) in enumerate(items)]
    q = EventQueue(start)
    for e in reversed(events):
        q.schedule(e)
    end = start.add_days(60)
    assert q.pop_due(end) == sorted(events, key=lambda e: (e.date, e.priority, e.event_id))
    assert q.pop_due(end) == []


@settings(max_examples=15, derandomize=True, database=None, deadline=None)
@given(st.text(alphabet="abcxyz0123456789-", min_size=1, max_size=12), st.integers(1, 36))
def test_autonomy_replay_reproduces_any_seed(seed, months):
    world = AutonomousWorld("prop-world", seed)
    for _ in range(months):
        world.advance(world.clock.version)
    replay = AutonomousWorld.replay("prop-world", seed, world.months)
    assert replay.months == world.months
    assert replay.actors == world.actors
    assert len(world.actors) == 50
