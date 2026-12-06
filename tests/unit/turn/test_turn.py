import unittest
from dataclasses import FrozenInstanceError

from koa_engine.time import GameDate, START_DATE
from koa_engine.turn import TurnState, advance_month


class TurnCoordinatorTests(unittest.TestCase):
    def test_advance_is_pure_and_deterministic(self):
        state = TurnState(START_DATE, 0)
        result = advance_month(state, 0)
        self.assertEqual(result, TurnState(GameDate(842, 2, 1), 1))
        self.assertEqual(advance_month(state, 0), result)
        self.assertEqual(state, TurnState(START_DATE, 0))
        self.assertIsNot(result, state)
        with self.assertRaises(FrozenInstanceError):
            state.version = 1

    def test_year_boundary_and_day_preservation(self):
        state = TurnState(GameDate(842, 12, 30), 41)
        self.assertEqual(advance_month(state, 41), TurnState(GameDate(843, 1, 30), 42))

    def test_repeated_turns_advance_exactly_one_year(self):
        state = TurnState(GameDate(842, 5, 17), 7)
        for version in range(7, 19):
            state = advance_month(state, version)
        self.assertEqual(state, TurnState(GameDate(843, 5, 17), 19))

    def test_mismatched_versions_are_rejected(self):
        state = TurnState(START_DATE, 2)
        for expected in (1, 3):
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                advance_month(state, expected)
        self.assertEqual(state, TurnState(START_DATE, 2))

    def test_invalid_state_and_versions(self):
        for value in (True, 1.0, "1", None):
            with self.subTest(version=value):
                with self.assertRaises(TypeError):
                    TurnState(START_DATE, value)
                with self.assertRaises(TypeError):
                    advance_month(TurnState(START_DATE, 0), value)
        with self.assertRaises(ValueError):
            TurnState(START_DATE, -1)
        with self.assertRaises(ValueError):
            advance_month(TurnState(START_DATE, 0), -1)
        with self.assertRaises(TypeError):
            TurnState("842-01-01", 0)
        with self.assertRaises(TypeError):
            advance_month(None, 0)


if __name__ == "__main__":
    unittest.main()
