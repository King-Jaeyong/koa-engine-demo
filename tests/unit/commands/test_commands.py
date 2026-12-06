import unittest
from dataclasses import FrozenInstanceError

from koa_engine.commands import CommandEnvelope, validate_command


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.command = CommandEnvelope("cmd-1", "actor-1", "world-1", 0, "move")

    def test_valid_command_is_immutable_and_validation_is_pure(self):
        before = CommandEnvelope("cmd-1", "actor-1", "world-1", 0, "move")
        actions = {"move", "wait"}
        self.assertIsNone(validate_command(self.command, "actor-1", "world-1", 0, actions))
        self.assertIsNone(validate_command(self.command, "actor-1", "world-1", 0, actions))
        self.assertEqual(self.command, before)
        self.assertEqual(actions, {"move", "wait"})
        with self.assertRaises(FrozenInstanceError):
            self.command.actor = "another"

    def test_boundary_values_and_exact_comparison(self):
        command = CommandEnvelope(" x ", " a ", " w ", 10**100, " Move ")
        validate_command(command, " a ", " w ", 10**100, frozenset({" Move "}))
        for actor, world, version, actions in (
            ("a", " w ", 10**100, {" Move "}),
            (" a ", "w", 10**100, {" Move "}),
            (" a ", " w ", 10**100 - 1, {" Move "}),
            (" a ", " w ", 10**100, {"move"}),
            (" a ", " w ", 10**100, set()),
        ):
            with self.subTest(actor=actor, world=world, version=version, actions=actions):
                with self.assertRaises(ValueError):
                    validate_command(command, actor, world, version, actions)

    def test_invalid_envelope_fields(self):
        fields = dict(command_id="id", actor="actor", world="world", expected_version=0, action="move")
        for name in ("command_id", "actor", "world", "action"):
            for value in ("", " \t\n"):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    CommandEnvelope(**{**fields, name: value})
            for value in (None, 1, b"id"):
                with self.subTest(name=name, value=value), self.assertRaises(TypeError):
                    CommandEnvelope(**{**fields, name: value})
        for value in (True, 1.0, "1", None):
            with self.subTest(version=value), self.assertRaises(TypeError):
                CommandEnvelope(**{**fields, "expected_version": value})
        with self.assertRaises(ValueError):
            CommandEnvelope(**{**fields, "expected_version": -1})

    def test_invalid_validation_context(self):
        for args, error in (
            ((None, "actor-1", "world-1", 0, {"move"}), TypeError),
            ((self.command, None, "world-1", 0, {"move"}), TypeError),
            ((self.command, " ", "world-1", 0, {"move"}), ValueError),
            ((self.command, "actor-1", None, 0, {"move"}), TypeError),
            ((self.command, "actor-1", "", 0, {"move"}), ValueError),
            ((self.command, "actor-1", "world-1", True, {"move"}), TypeError),
            ((self.command, "actor-1", "world-1", -1, {"move"}), ValueError),
            ((self.command, "actor-1", "world-1", 0, ["move"]), TypeError),
            ((self.command, "actor-1", "world-1", 0, {1}), TypeError),
            ((self.command, "actor-1", "world-1", 0, {" "}), ValueError),
        ):
            with self.subTest(args=args), self.assertRaises(error):
                validate_command(*args)


if __name__ == "__main__":
    unittest.main()
