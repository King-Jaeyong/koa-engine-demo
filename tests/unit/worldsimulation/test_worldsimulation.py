import unittest

from koa_engine.events import Event
from koa_engine.time import GameDate
from koa_engine.worldsimulation import MonthlyRecord, WorldSimulation
from koa_engine.worldstate import prototype_world


def policy(world, clock):
    return (Event(f"{world.characters[0].identifier}-{clock.version}",
                  clock.date.add_days(29), clock.version % 3),)


class SimulationTests(unittest.TestCase):
    def test_1200_turns_replay_and_reproducibility(self):
        simulations = [WorldSimulation("world", policy) for _ in range(2)]
        for turn in range(1200):
            for sim in simulations:
                sim.advance(turn)
        first, second = simulations
        self.assertEqual(first.clock.date, GameDate(942, 1, 1))
        self.assertEqual(first.clock.version, 1200)
        self.assertEqual(first.records, second.records)
        self.assertEqual(first.months, second.months)
        self.assertEqual(first.world, prototype_world())
        self.assertTrue({t.nation_id for t in first.world.territories} <=
                        {n.identifier for n in first.world.nations})
        self.assertTrue({c.territory_id for c in first.world.characters} <=
                        {t.identifier for t in first.world.territories})
        replay = WorldSimulation.replay("world", first.world, first.months)
        self.assertEqual(replay.clock, first.clock)
        self.assertEqual(replay.records, first.records)
        self.assertEqual(replay.replay_events(2), first.replay_events()[:2])

    def test_empty_and_multiple_events_at_boundaries(self):
        def events(world, clock):
            if clock.version == 0:
                return ()
            return (Event("start", clock.date, 1),
                    Event("end", clock.date.add_days(29), 0))
        sim = WorldSimulation("w", events)
        sim.advance(0)
        sim.advance(1)
        self.assertEqual(sim.clock.date, GameDate(842, 3, 1))
        self.assertEqual(len(sim.records), 2)
        self.assertEqual(WorldSimulation.replay("w", sim.world, sim.months).clock, sim.clock)

    def test_rejected_batch_is_atomic_and_version_checked_before_policy(self):
        calls = []
        def bad(world, clock):
            calls.append(clock.version)
            return (Event("good", clock.date, 0), Event("bad", clock.date.add_months(1), 0))
        sim = WorldSimulation("w", bad)
        with self.assertRaises(ValueError):
            sim.advance(1)
        self.assertEqual(calls, [])
        with self.assertRaises(ValueError):
            sim.advance(0)
        self.assertEqual(sim.clock.version, 0)
        self.assertEqual(sim.records, ())
        self.assertEqual(sim.months, ())

    def test_invalid_events_replay_and_inputs(self):
        for batch, error in [((None,), TypeError),
                             ((Event("x", GameDate(841, 12, 30), 0),), ValueError),
                             ((Event("x", GameDate(842, 1, 1), 0),
                               Event("x", GameDate(842, 1, 2), 0)), ValueError),
                             ((Event("a", GameDate(842, 1, 2), 0),
                               Event("b", GameDate(842, 1, 1), 0)), ValueError)]:
            with self.subTest(batch=batch), self.assertRaises(error):
                WorldSimulation.replay("w", prototype_world(), [MonthlyRecord(batch)])
        with self.assertRaises(TypeError):
            WorldSimulation("w", None)
        with self.assertRaises(TypeError):
            WorldSimulation("w", policy, object())
        with self.assertRaises(ValueError):
            WorldSimulation("", policy)
        with self.assertRaises(TypeError):
            WorldSimulation.replay("w", prototype_world(), [()])
        sim = WorldSimulation("w", policy)
        with self.assertRaises(TypeError):
            sim.advance(True)
        self.assertEqual(sim.clock.version, 0)


if __name__ == "__main__":
    unittest.main()
