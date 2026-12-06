import unittest
from dataclasses import FrozenInstanceError

from koa_engine.events import Event
from koa_engine.time import START_DATE
from koa_engine.worldhistory import HistoryRecord, WorldHistory


class WorldHistoryTests(unittest.TestCase):
    def test_record_and_replay_identical_versioned_inputs(self):
        events = [Event("z", START_DATE, 3), Event("a", START_DATE, -1),
                  Event("next", START_DATE.add_days(1), 0)]
        histories = [WorldHistory("world"), WorldHistory("world")]
        for history in histories:
            for version, event in enumerate(events):
                self.assertEqual(history.record(event, version),
                                 HistoryRecord("world", version + 1, event))
        self.assertEqual(histories[0].records, histories[1].records)
        self.assertEqual(histories[0].replay(), tuple(events))
        self.assertEqual(histories[0].replay(2), tuple(events[:2]))
        self.assertEqual(histories[0].replay(0), ())
        self.assertEqual(histories[0].version, 3)

    def test_empty_and_independent_worlds(self):
        first, second = WorldHistory("one"), WorldHistory("two")
        self.assertEqual(first.records, ())
        self.assertEqual(first.replay(), ())
        event = Event("same", START_DATE, 0)
        first.record(event, 0)
        second.record(event, 0)
        self.assertNotEqual(first.records, second.records)
        self.assertEqual(first.replay(), second.replay())

    def test_rejected_records_leave_history_unchanged(self):
        history = WorldHistory("world")
        event = Event("id", START_DATE.add_days(1), 0)
        history.record(event, 0)
        for candidate, version, error in [
            (Event("other", START_DATE, 0), 1, ValueError),
            (event, 1, ValueError), (event, 0, ValueError),
            (None, 1, TypeError), (event, True, TypeError),
            (event, -1, ValueError),
        ]:
            with self.subTest(candidate=candidate, version=version):
                with self.assertRaises(error):
                    history.record(candidate, version)
                self.assertEqual(history.replay(), (event,))
                self.assertEqual(history.version, 1)
        history.record(Event("other", event.date, 0), 1)
        self.assertEqual(history.version, 2)

    def test_invalid_inputs_and_immutable_records(self):
        for value in (None, 1, b"world"):
            with self.subTest(value=value), self.assertRaises(TypeError):
                WorldHistory(value)
        for value in ("", "  ", "\ud800"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                WorldHistory(value)
        history = WorldHistory("world")
        for value, error in ((True, TypeError), (1.0, TypeError),
                             (-1, ValueError), (1, ValueError)):
            with self.subTest(value=value), self.assertRaises(error):
                history.replay(value)
        event = Event("id", START_DATE, 0)
        for version in (0, -1):
            with self.assertRaises(ValueError):
                HistoryRecord("world", version, event)
        with self.assertRaises(TypeError):
            HistoryRecord("world", 1, None)
        record = history.record(event, 0)
        with self.assertRaises(FrozenInstanceError):
            record.version = 2
        snapshot = history.records
        history.record(Event("second", START_DATE, 0), 1)
        self.assertEqual(snapshot, (record,))


if __name__ == "__main__":
    unittest.main()
