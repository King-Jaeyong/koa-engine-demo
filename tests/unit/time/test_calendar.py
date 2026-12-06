import unittest

from koa_engine.time import GameDate, START_DATE


class GameCalendarTests(unittest.TestCase):
    def test_start_date(self):
        self.assertEqual(START_DATE, GameDate(842, 1, 1))

    def test_day_addition_across_boundaries(self):
        self.assertEqual(GameDate(842, 1, 30).add_days(1), GameDate(842, 2, 1))
        self.assertEqual(GameDate(842, 12, 30).add_days(1), GameDate(843, 1, 1))
        self.assertEqual(START_DATE.add_days(-1), GameDate(841, 12, 30))
        self.assertEqual(START_DATE.add_days(0), START_DATE)

    def test_month_addition_across_boundaries(self):
        date = GameDate(842, 12, 30)
        self.assertEqual(date.add_months(1), GameDate(843, 1, 30))
        self.assertEqual(date.add_months(-12), GameDate(841, 12, 30))
        self.assertEqual(date.add_months(0), date)

    def test_thousand_year_advance(self):
        expected = GameDate(1842, 1, 1)
        self.assertEqual(START_DATE.add_days(360 * 1000), expected)
        self.assertEqual(START_DATE.add_months(12 * 1000), expected)

    def test_invalid_dates(self):
        for month, day in ((0, 1), (13, 1), (1, 0), (1, 31)):
            with self.subTest(month=month, day=day), self.assertRaises(ValueError):
                GameDate(842, month, day)
        for values in ((842.0, 1, 1), (842, True, 1), (842, 1, "1")):
            with self.subTest(values=values), self.assertRaises(TypeError):
                GameDate(*values)

    def test_offsets_must_be_integers(self):
        for offset in (1.0, True, "1"):
            with self.subTest(offset=offset):
                with self.assertRaises(TypeError):
                    START_DATE.add_days(offset)
                with self.assertRaises(TypeError):
                    START_DATE.add_months(offset)


if __name__ == "__main__":
    unittest.main()
