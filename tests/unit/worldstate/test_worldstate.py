import unittest
from dataclasses import FrozenInstanceError, replace

from koa_engine.worldstate import (
    Character,
    Nation,
    Territory,
    WorldState,
    prototype_world,
)


class WorldStateTests(unittest.TestCase):
    def setUp(self):
        self.world = prototype_world()

    def test_fixture_is_deterministic_and_complete(self):
        self.assertEqual(self.world, prototype_world())
        self.assertEqual(tuple(map(len, (self.world.nations, self.world.territories,
                                         self.world.characters))), (3, 12, 50))
        ids = [item.identifier for group in (self.world.nations, self.world.territories,
                                              self.world.characters) for item in group]
        self.assertEqual(len(set(ids)), 65)
        self.assertTrue(all(identifier.startswith("fixture-") for identifier in ids))
        self.assertTrue({t.nation_id for t in self.world.territories} <=
                        {n.identifier for n in self.world.nations})
        self.assertTrue({c.territory_id for c in self.world.characters} <=
                        {t.identifier for t in self.world.territories})
        self.assertEqual(tuple(n.name for n in self.world.nations),
                         ("Northmark", "Saltreach", "Emberfall"))
        self.assertEqual(len({c.name for c in self.world.characters}), 50)
        self.assertEqual(self.world.characters[0].name, "Aren-0001")
        self.assertEqual(self.world.characters[-1].name, "Juneth-0050")

    def test_immutable_and_defensively_copied(self):
        nations = list(self.world.nations)
        world = WorldState(nations, list(self.world.territories), list(self.world.characters))
        nations.clear()
        self.assertEqual(world, self.world)
        with self.assertRaises(FrozenInstanceError):
            world.nations = ()
        with self.assertRaises(FrozenInstanceError):
            world.characters[0].identifier = "changed"
        with self.assertRaises(TypeError):
            world.territories[0] = world.territories[1]

    def test_count_boundaries_and_wrong_entries(self):
        for field in ("nations", "territories", "characters"):
            values = getattr(self.world, field)
            for invalid in (values[:-1], values + (values[0],)):
                with self.subTest(field=field, count=len(invalid)), self.assertRaises(ValueError):
                    replace(self.world, **{field: invalid})
            with self.subTest(field=field), self.assertRaises(TypeError):
                replace(self.world, **{field: (object(),) + values[1:]})

    def test_duplicate_identifiers_within_and_across_types(self):
        nations = self.world.nations
        with self.assertRaises(ValueError):
            replace(self.world, nations=(nations[0], nations[0], nations[2]))
        characters = self.world.characters
        with self.assertRaises(ValueError):
            replace(self.world, characters=(replace(characters[0], identifier=nations[0].identifier),)
                    + characters[1:])
        with self.assertRaises(ValueError):
            replace(self.world, nations=(replace(nations[0], name=nations[1].name),)
                    + nations[1:])
        with self.assertRaises(ValueError):
            replace(self.world, characters=(replace(characters[0], name=characters[1].name),)
                    + characters[1:])

    def test_missing_and_wrong_type_references(self):
        territories = self.world.territories
        characters = self.world.characters
        for ref in ("missing", characters[0].identifier):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                replace(self.world, territories=(replace(territories[0], nation_id=ref),)
                        + territories[1:])
        for ref in ("missing", self.world.nations[0].identifier):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                replace(self.world, characters=(replace(characters[0], territory_id=ref),)
                        + characters[1:])

    def test_identifier_validation_and_exact_comparison(self):
        for cls, args in ((Nation, ("id",)), (Territory, ("id", "ref")),
                          (Character, ("id", "ref"))):
            for index in range(len(args)):
                for value, error in ((None, TypeError), (1, TypeError), ("", ValueError),
                                     (" \t", ValueError), ("\ud800", ValueError)):
                    modified = list(args)
                    modified[index] = value
                    with self.subTest(cls=cls, index=index, value=value), self.assertRaises(error):
                        cls(*modified)
        nations = self.world.nations
        changed = (Nation(nations[0].identifier + " "),) + nations[1:]
        with self.assertRaises(ValueError):
            replace(self.world, nations=changed)


if __name__ == "__main__":
    unittest.main()
