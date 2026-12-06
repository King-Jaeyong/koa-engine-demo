import unittest
from dataclasses import FrozenInstanceError

from koa_engine.worldclock import (
    GameDate, START_DATE, TurnState, advance_clock, initial_clock,
)


class WorldClockTests(unittest.TestCase):
    def test_initial_state_and_single_turn(self):
        state = initial_clock()
        self.assertEqual(state, TurnState(GameDate(842, 1, 1), 0))
        self.assertEqual(START_DATE, state.date)
        self.assertEqual(advance_clock(state, 0), TurnState(GameDate(842, 2, 1), 1))
        self.assertEqual(state, initial_clock())
        with self.assertRaises(FrozenInstanceError):
            state.version = 1

    def test_month_and_year_boundaries_preserve_day(self):
        state = TurnState(GameDate(842, 11, 30), 5)
        state = advance_clock(state, 5)
        self.assertEqual(state, TurnState(GameDate(842, 12, 30), 6))
        self.assertEqual(advance_clock(state, 6), TurnState(GameDate(843, 1, 30), 7))
        self.assertEqual(GameDate(842, 12, 30).add_days(1), GameDate(843, 1, 1))
        self.assertEqual(GameDate(842, 2, 30).add_days(1), GameDate(842, 3, 1))

    def test_replay_every_month_for_100_years(self):
        state = initial_clock()
        for turn in range(1200):
            self.assertEqual(state.date, GameDate(842 + turn // 12, turn % 12 + 1, 1))
            self.assertEqual(state.version, turn)
            state = advance_clock(state, turn)
        self.assertEqual(state, TurnState(GameDate(942, 1, 1), 1200))
        self.assertEqual(START_DATE.add_days(360 * 100), state.date)
        self.assertEqual(START_DATE.add_months(1200), state.date)
        self.assertEqual(GameDate(941, 12, 30).add_days(1), state.date)

    def test_invalid_dates_and_offsets(self):
        for month, day in ((0, 1), (13, 1), (1, 0), (1, 31)):
            with self.subTest(month=month, day=day), self.assertRaises(ValueError):
                GameDate(842, month, day)
        for values in ((True, 1, 1), (842, 1.0, 1), (842, 1, '1')):
            with self.subTest(values=values), self.assertRaises(TypeError):
                GameDate(*values)
        for offset in (True, 1.5, '1'):
            with self.subTest(offset=offset), self.assertRaises(TypeError):
                START_DATE.add_days(offset)
            with self.subTest(offset=offset), self.assertRaises(TypeError):
                START_DATE.add_months(offset)

    def test_invalid_advance_preserves_state(self):
        state = initial_clock()
        for version in (-1, 1):
            with self.subTest(version=version), self.assertRaises(ValueError):
                advance_clock(state, version)
        for version in (True, 0.0, '0'):
            with self.subTest(version=version), self.assertRaises(TypeError):
                advance_clock(state, version)
        with self.assertRaises(TypeError):
            advance_clock(None, 0)
        self.assertEqual(state, initial_clock())


if __name__ == '__main__':
    unittest.main()
