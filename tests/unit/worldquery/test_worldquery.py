import unittest
from dataclasses import FrozenInstanceError, replace

from koa_engine.worldquery import WorldQuery
from koa_engine.worldstate import WorldState, prototype_world


class WorldQueryTests(unittest.TestCase):
    def setUp(self):
        self.world = prototype_world()
        self.query = WorldQuery(self.world)

    def test_lists_and_exact_lookups(self):
        for name in ("nation", "territory", "character"):
            plural = {"nation": "nations", "territory": "territories",
                      "character": "characters"}[name]
            items = getattr(self.query, plural)()
            self.assertEqual(items, getattr(self.world, plural))
            for item in items:
                self.assertIs(getattr(self.query, name)(item.identifier), item)

    def test_order_independent_of_input_order(self):
        reversed_world = WorldState(*(tuple(reversed(getattr(self.world, name)))
                                      for name in ("nations", "territories", "characters")))
        query = WorldQuery(reversed_world)
        for name in ("nations", "territories", "characters"):
            self.assertEqual(getattr(query, name)(), getattr(self.query, name)())
        self.assertEqual(query.territories(self.world.nations[0].identifier),
                         self.query.territories(self.world.nations[0].identifier))
        self.assertEqual(query.characters(self.world.territories[0].identifier),
                         self.query.characters(self.world.territories[0].identifier))

    def test_relationship_filters_and_empty_results(self):
        for nation in self.world.nations:
            self.assertEqual(self.query.territories(nation.identifier),
                             tuple(t for t in self.world.territories if t.nation_id == nation.identifier))
        for territory in self.world.territories:
            self.assertEqual(self.query.characters(territory.identifier),
                             tuple(c for c in self.world.characters if c.territory_id == territory.identifier))
        first = self.world.territories[0].identifier
        characters = tuple(replace(c, territory_id=first) for c in self.world.characters)
        query = WorldQuery(replace(self.world, characters=characters))
        self.assertEqual(query.characters(self.world.territories[1].identifier), ())

    def test_invalid_and_wrong_kind_identifiers(self):
        for method in (self.query.nation, self.query.territory, self.query.character):
            for value in (None, 3, b"id"):
                with self.subTest(method=method, value=value), self.assertRaises(TypeError):
                    method(value)
            for value in ("", " \t", "\ud800"):
                with self.subTest(method=method, value=repr(value)), self.assertRaises(ValueError):
                    method(value)
            with self.assertRaises(KeyError):
                method("missing")
        for method, value in ((self.query.nation, self.world.territories[0].identifier),
                              (self.query.territory, self.world.characters[0].identifier),
                              (self.query.character, self.world.nations[0].identifier),
                              (self.query.territories, self.world.characters[0].identifier),
                              (self.query.characters, self.world.nations[0].identifier)):
            with self.assertRaises(KeyError):
                method(value)
        for method in (self.query.territories, self.query.characters):
            with self.assertRaises(ValueError):
                method(" ")
            with self.assertRaises(TypeError):
                method(42)

    def test_identifiers_are_exact_and_results_immutable(self):
        identifier = self.world.nations[0].identifier
        for value in (identifier.upper(), identifier + " "):
            with self.assertRaises(KeyError):
                self.query.nation(value)
        self.assertIsInstance(self.query.nations(), tuple)
        with self.assertRaises(FrozenInstanceError):
            self.query.nations()[0].identifier = "changed"
        with self.assertRaises(TypeError):
            WorldQuery(object())


if __name__ == "__main__":
    unittest.main()
