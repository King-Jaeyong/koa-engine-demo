import hashlib
import json
import unittest
from dataclasses import replace

from koa_engine.time import GameDate
from koa_engine.worldautonomy import AutonomousWorld, Decision
from koa_engine.worldautonomy import validate_autonomous_prototype


class AutonomousWorldTests(unittest.TestCase):
    def test_initial_named_population_and_approved_personality(self):
        world = AutonomousWorld("one", "seed")
        self.assertEqual(len(world.actors), 50)
        self.assertEqual(len({actor.name for actor in world.actors}), 50)
        self.assertEqual(len({actor.identifier for actor in world.actors}), 50)
        self.assertEqual({actor.identifier: actor.territory_id for actor in world.actors},
                         {character.identifier: character.territory_id
                          for character in world.world.characters})
        self.assertEqual(len({actor.species for actor in world.actors}), 8)
        self.assertEqual(world.total_population, 1970)
        self.assertEqual(world.actors, AutonomousWorld("one", "seed").actors)
        self.assertEqual(world.actors, AutonomousWorld("one", "other").actors)
        self.assertEqual(
            tuple(actor.name for actor in world.actors),
            tuple(character.name for character in world.world.characters),
        )
        roster = [(actor.identifier, actor.name, actor.species, actor.goal,
                   actor.traits, actor.values) for actor in world.actors]
        digest = hashlib.sha256(json.dumps(
            roster, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(
            digest,
            "f075a5de9c55d56bceabc6b0c3c35e983c810d8e0a56a4438093e59515d1f98b",
        )

    def test_month_changes_state_and_stale_turn_is_atomic(self):
        world = AutonomousWorld("one")
        before = world.actors
        record = world.advance(0)
        self.assertEqual(record.version, 1)
        self.assertEqual(len(record.decisions), 50)
        self.assertNotEqual(world.actors, before)
        self.assertEqual(world.clock.date, GameDate(842, 2, 1))
        with self.assertRaises(ValueError):
            world.advance(0)
        self.assertEqual(world.months, (record,))
        self.assertEqual(world.clock.version, 1)

    def test_invalid_action_or_target_does_not_commit(self):
        world = AutonomousWorld("one")
        actors = world.actors
        decisions = [Decision(actor.identifier, "practice") for actor in actors]
        decisions[0] = replace(decisions[0], action="combat")
        with self.assertRaises(ValueError):
            world.advance(0, decisions)
        self.assertEqual(world.clock.version, 0)
        self.assertEqual(world.actors, actors)
        decisions[0] = Decision(actors[0].identifier, "socialize", actors[0].identifier)
        with self.assertRaises(ValueError):
            world.advance(0, decisions)
        self.assertEqual(world.clock.version, 0)
        with self.assertRaises(ValueError):
            world.advance(0, decisions[:-1])

    def test_social_command_updates_directional_relationship(self):
        world = AutonomousWorld("one")
        actors = world.actors
        source = actors[0]
        target = next(actor for actor in actors
                      if actor.identifier != source.identifier and
                      actor.territory_id == source.territory_id)
        decisions = [Decision(actor.identifier, "practice") for actor in actors]
        decisions[0] = Decision(source.identifier, "socialize", target.identifier)
        world.advance(0, decisions)
        self.assertIn((source.identifier, target.identifier, 1), world.relations)
        self.assertNotIn((target.identifier, source.identifier, 1), world.relations)

    def test_recorded_replay_and_tamper_detection(self):
        world = AutonomousWorld("one")
        for version in range(3):
            world.advance(version)
        replay = AutonomousWorld.replay("one", "demo-seed", world.months)
        self.assertEqual(replay.actors, world.actors)
        self.assertEqual(replay.relations, world.relations)
        changed = (replace(world.months[0], state_digest="0" * 64),) + world.months[1:]
        with self.assertRaises(ValueError):
            AutonomousWorld.replay("one", "demo-seed", changed)

    def test_exhausted_population_blocks_death_without_partial_turn(self):
        world = AutonomousWorld("one")
        first = world.actors[0]
        world._actors[first.identifier] = replace(
            first, age_months=first.lifespan_months - 1)
        world._unnamed[(first.territory_id, first.species)] = 0
        before = world.actors
        with self.assertRaisesRegex(ValueError, "promotion"):
            world.advance(0)
        self.assertEqual(world.clock.version, 0)
        self.assertEqual(world.actors, before)
        self.assertEqual(world.months, ())

    def test_100_years_changes_population_and_replays(self):
        report = validate_autonomous_prototype()
        self.assertEqual((report.months, report.decisions), (1200, 60000))
        self.assertEqual((report.final_named, report.final_version), (50, 1200))
        self.assertEqual(report.final_date, GameDate(942, 1, 1))
        self.assertGreater(report.deaths, 0)
        self.assertEqual(report.deaths, report.promotions)
        self.assertEqual(report.initial_population - report.final_population,
                         report.deaths)


if __name__ == "__main__":
    unittest.main()
