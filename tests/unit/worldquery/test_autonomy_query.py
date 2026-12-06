"""Live M2 world query compatibility and snapshot behavior."""

import unittest
from dataclasses import FrozenInstanceError

from koa_engine.worldautonomy import AutonomousWorld
from koa_engine.worldquery import AutonomyQuery


class AutonomyQueryTests(unittest.TestCase):
    def setUp(self):
        self.simulation = AutonomousWorld("query-world")
        self.query = AutonomyQuery(self.simulation)

    def test_initial_ids_match_existing_world_and_filter_by_territory(self):
        expected = {character.identifier: character.territory_id
                    for character in self.simulation.world.characters}
        actual = {actor.identifier: actor.territory_id
                  for actor in self.query.actors()}
        self.assertEqual(actual, expected)
        self.assertEqual(self.query.nations(), self.simulation.world.nations)
        self.assertEqual(self.query.territories(), self.simulation.world.territories)
        for territory in self.simulation.world.territories:
            selected = self.query.actors(territory.identifier)
            self.assertEqual(
                selected,
                tuple(actor for actor in self.query.actors()
                      if actor.territory_id == territory.identifier),
            )
            for actor in selected:
                self.assertEqual(self.query.actor(actor.identifier), actor)

    def test_snapshot_does_not_change_after_month_advance(self):
        original = self.query.actors()
        initial_date, initial_version = self.query.date, self.query.version
        self.simulation.advance(0)
        later = AutonomyQuery(self.simulation)
        self.assertEqual(self.query.actors(), original)
        self.assertEqual(self.query.date, initial_date)
        self.assertEqual(self.query.version, initial_version)
        self.assertEqual(later.version, initial_version + 1)
        self.assertNotEqual(later.actors(), original)
        self.assertEqual(later.total_population, self.query.total_population)
        self.assertTrue(later.relationships())
        for actor_id, target_id, score in later.relationships():
            self.assertEqual(score, 1)
            self.assertIn((actor_id, target_id, score),
                          later.relationships(actor_id))
        with self.assertRaises(FrozenInstanceError):
            original[0].name = "changed"

    def test_invalid_lookup_and_wrong_input(self):
        for value, error in ((None, TypeError), (2, TypeError),
                             ("", ValueError), ("missing", KeyError)):
            with self.subTest(value=value), self.assertRaises(error):
                self.query.actor(value)
        with self.assertRaises(KeyError):
            self.query.actors("missing-territory")
        with self.assertRaises(KeyError):
            self.query.relationships("missing-actor")
        with self.assertRaises(TypeError):
            AutonomyQuery(object())


if __name__ == "__main__":
    unittest.main()
