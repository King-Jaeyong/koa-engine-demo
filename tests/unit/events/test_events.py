import unittest
from dataclasses import FrozenInstanceError

from koa_engine.events import Event, EventQueue
from koa_engine.time import GameDate, START_DATE


class EventQueueTests(unittest.TestCase):
    def test_order_is_independent_of_insertion_order(self):
        tomorrow = START_DATE.add_days(1)
        events = [Event("z", START_DATE, 1), Event("b", START_DATE, -1),
                  Event("a", START_DATE, -1), Event("early-priority", tomorrow, -100)]
        for inputs in (events, list(reversed(events))):
            queue = EventQueue(START_DATE)
            for event in inputs:
                queue.schedule(event)
            self.assertEqual(queue.pop_due(tomorrow), [events[2], events[1], events[0], events[3]])
            self.assertEqual(queue.pop_due(tomorrow), [])

    def test_due_boundary_future_retained_and_same_day_scheduling(self):
        queue = EventQueue(START_DATE)
        today = Event("today", START_DATE, 0)
        future = Event("future", START_DATE.add_days(1), 0)
        queue.schedule(future)
        queue.schedule(today)
        self.assertEqual(queue.pop_due(START_DATE), [today])
        same_day = Event("later", START_DATE, 0)
        queue.schedule(same_day)
        self.assertEqual(queue.pop_due(START_DATE), [same_day])
        self.assertEqual(queue.pop_due(future.date), [future])
        self.assertEqual(queue.current_date, future.date)
        self.assertEqual(queue.pop_due(future.date.add_days(100)), [])

    def test_duplicate_ids_stay_reserved_after_delivery(self):
        queue = EventQueue(START_DATE)
        event = Event("id", START_DATE, 0)
        queue.schedule(event)
        with self.assertRaises(ValueError):
            queue.schedule(Event("id", START_DATE.add_days(1), 2))
        self.assertEqual(queue.pop_due(START_DATE), [event])
        with self.assertRaises(ValueError):
            queue.schedule(event)
        queue.schedule(Event(" id ", START_DATE, 0))
        self.assertEqual(len(queue.pop_due(START_DATE)), 1)

    def test_past_rejection_and_failed_calls_do_not_change_queue(self):
        queue = EventQueue(START_DATE)
        event = Event("id", START_DATE.add_days(2), 0)
        queue.schedule(event)
        queue.pop_due(START_DATE.add_days(1))
        with self.assertRaises(ValueError):
            queue.schedule(Event("new", START_DATE, 0))
        with self.assertRaises(ValueError):
            queue.pop_due(START_DATE)
        self.assertEqual(queue.current_date, START_DATE.add_days(1))
        queue.schedule(Event("new", START_DATE.add_days(1), 0))
        self.assertEqual([e.event_id for e in queue.pop_due(event.date)], ["new", "id"])

    def test_invalid_types_values_and_immutability(self):
        for value in (None, 1, b"id"):
            with self.subTest(value=value), self.assertRaises(TypeError):
                Event(value, START_DATE, 0)
        for value in ("", " \t"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Event(value, START_DATE, 0)
        for value in (None, True, 1.5, "1"):
            with self.subTest(value=value), self.assertRaises(TypeError):
                Event("id", START_DATE, value)
        with self.assertRaises(TypeError):
            Event("id", "842-01-01", 0)
        with self.assertRaises(TypeError):
            EventQueue(None)
        queue = EventQueue(START_DATE)
        with self.assertRaises(TypeError):
            queue.schedule(None)
        with self.assertRaises(TypeError):
            queue.pop_due(None)
        event = Event("id", GameDate(842, 12, 30), 10**100)
        with self.assertRaises(FrozenInstanceError):
            event.event_id = "changed"
        queue.schedule(event)
        self.assertEqual(queue.pop_due(GameDate(843, 1, 1)), [event])


if __name__ == "__main__":
    unittest.main()
