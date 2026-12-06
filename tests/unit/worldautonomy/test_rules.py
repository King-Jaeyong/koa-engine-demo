"""Owner-approved basic NPC rules stay reflected in the engine."""

import unittest
from dataclasses import replace

from koa_engine.worldautonomy import AutonomousWorld, Decision
from koa_engine.worldautonomy.rules import (
    FATIGUE_RECOVERY_THRESHOLD,
    LIFESPAN_YEARS,
    PRACTICE_FATIGUE_GAIN,
    PRACTICE_GAIN,
    RECOVERY_FATIGUE_REDUCTION,
    SOCIAL_FAMILIARITY_GAIN,
    SOCIAL_FATIGUE_GAIN,
)


class ApprovedRulesTests(unittest.TestCase):
    def test_approved_values_and_lifespans(self):
        self.assertEqual(
            (FATIGUE_RECOVERY_THRESHOLD, RECOVERY_FATIGUE_REDUCTION,
             SOCIAL_FAMILIARITY_GAIN, SOCIAL_FATIGUE_GAIN,
             PRACTICE_GAIN, PRACTICE_FATIGUE_GAIN),
            (60, 20, 1, 3, 1, 6),
        )
        self.assertEqual(LIFESPAN_YEARS, (90, 400, 215, 80, 110, 325, 550, 600))
        world = AutonomousWorld("rules")
        self.assertEqual(
            tuple(actor.lifespan_months // 12 for actor in world.actors[:8]),
            LIFESPAN_YEARS,
        )

    def test_approved_effects_on_the_official_writer(self):
        world = AutonomousWorld("rules")
        first, second, third = world.actors[:3]
        target = next(actor for actor in world.actors
                      if actor.territory_id == second.territory_id
                      and actor.identifier != second.identifier)
        world._actors[first.identifier] = replace(first, fatigue=60)
        self.assertEqual(world._choose(world.actor(first.identifier), world._actors),
                         Decision(first.identifier, "recover"))
        decisions = [Decision(actor.identifier, "recover") for actor in world.actors]
        decisions[1] = Decision(second.identifier, "socialize", target.identifier)
        decisions[2] = Decision(third.identifier, "practice")
        world.advance(0, decisions)
        self.assertEqual(world.actor(first.identifier).fatigue, 40)
        self.assertEqual(world.actor(second.identifier).fatigue, 3)
        self.assertIn((second.identifier, target.identifier, 1), world.relations)
        self.assertEqual(world.actor(third.identifier).fatigue, 6)
        self.assertEqual(world.actor(third.identifier).practice, 1)


if __name__ == "__main__":
    unittest.main()
