import io
import unittest

from koa_engine.demo import run


class DemoTest(unittest.TestCase):
    def test_same_seed_is_reproducible(self):
        a, b = io.StringIO(), io.StringIO()
        run("seed-a", 12, out=a)
        run("seed-a", 12, out=b)
        self.assertEqual(a.getvalue(), b.getvalue())
        self.assertIn("replay_reproduces=True", a.getvalue())

    def test_tampered_history_is_rejected(self):
        from dataclasses import replace
        from koa_engine.worldautonomy import AutonomousWorld
        world = run("seed-a", 12, out=io.StringIO())
        months = list(world.months)
        months[5] = replace(months[5], state_digest="0" * 64)
        with self.assertRaises(ValueError):
            AutonomousWorld.replay("demo-world", "seed-a", months)

    def test_twelve_month_invariants(self):
        world = run("seed-a", 12, out=io.StringIO())
        self.assertEqual(len(world.months), 12)
        self.assertEqual(len(world.actors), 50)
        self.assertEqual(world.clock.version, 12)


if __name__ == "__main__":
    unittest.main()
