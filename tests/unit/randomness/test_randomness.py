import hashlib
import unittest
from dataclasses import FrozenInstanceError

from koa_engine.randomness import RandomStream


class RandomStreamTests(unittest.TestCase):
    def test_documented_derivation_and_repeatability(self):
        stream = RandomStream("seed", "battle", "é", "event")
        data = b"kingdom-of-ashes:random-stream:v1\x00"
        for part in (b"seed", b"battle", "é".encode(), b"event"):
            data += len(part).to_bytes(8, "big") + part
        data += (7).to_bytes(8, "big")
        expected = hashlib.sha256(data).digest()
        self.assertEqual(stream.block(7), expected)
        self.assertEqual(RandomStream("seed", "battle", "é", "event").block(7), expected)
        self.assertEqual(stream.integer(7), int.from_bytes(expected, "big"))

    def test_all_fields_and_counter_separate_streams(self):
        baseline = RandomStream("seed", "domain", "entity", "event")
        original = baseline.block(0)
        for stream in (RandomStream("other", "domain", "entity", "event"),
                       RandomStream("seed", "other", "entity", "event"),
                       RandomStream("seed", "domain", "other", "event"),
                       RandomStream("seed", "domain", "entity", "other")):
            with self.subTest(stream=stream):
                self.assertNotEqual(stream.block(0), original)
                for counter in range(10):
                    stream.block(counter)
                self.assertEqual(baseline.block(0), original)
        self.assertNotEqual(baseline.block(1), original)
        self.assertEqual(baseline.block(1), baseline.block(1))

    def test_framing_and_exact_text(self):
        self.assertNotEqual(RandomStream("ab", "c", "e", "f").block(0),
                            RandomStream("a", "bc", "e", "f").block(0))
        self.assertNotEqual(RandomStream("s", "d", "é", "f").block(0),
                            RandomStream("s", "d", "e\u0301", "f").block(0))
        self.assertNotEqual(RandomStream("s", "d", "e", "f").block(0),
                            RandomStream("s", "d", " e ", "f").block(0))

    def test_counter_boundaries_and_immutable_stream(self):
        stream = RandomStream("s", "d", "e", "f")
        for counter in (0, 2**64 - 1):
            self.assertEqual(len(stream.block(counter)), 32)
            self.assertTrue(0 <= stream.integer(counter) < 2**256)
        with self.assertRaises(FrozenInstanceError):
            stream.seed = "changed"
        for counter in (-1, 2**64):
            with self.subTest(counter=counter), self.assertRaises(ValueError):
                stream.block(counter)
        for counter in (True, None, 1.0, "0"):
            with self.subTest(counter=counter), self.assertRaises(TypeError):
                stream.block(counter)

    def test_invalid_fields(self):
        for index in range(4):
            for value, error in ((None, TypeError), (1, TypeError), (b"x", TypeError),
                                 ("", ValueError), (" \t", ValueError), ("\ud800", ValueError)):
                fields = ["s", "d", "e", "f"]
                fields[index] = value
                with self.subTest(index=index, value=value), self.assertRaises(error):
                    RandomStream(*fields)


if __name__ == "__main__":
    unittest.main()
