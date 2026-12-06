"""Immutable command envelopes and pure, context-based validation.

Actor and world identifiers are opaque strings. Validation compares them with
caller-supplied context; it does not authenticate an actor or execute a command.
"""

from dataclasses import dataclass
from typing import AbstractSet


def _identifier(value: str, name: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if not value.strip():
        raise ValueError(f"{name} must be nonempty")


def _version(value: int, name: str) -> None:
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must be non-negative")


@dataclass(frozen=True)
class CommandEnvelope:
    """The identifying fields of a command, without execution or payload."""

    command_id: str
    actor: str
    world: str
    expected_version: int
    action: str

    def __post_init__(self) -> None:
        for name in ("command_id", "actor", "world", "action"):
            _identifier(getattr(self, name), name)
        _version(self.expected_version, "expected_version")


def validate_command(
    command: CommandEnvelope,
    actor: str,
    world: str,
    version: int,
    allowed_actions: AbstractSet[str],
) -> None:
    """Reject a command that does not match the supplied validation context.

    Raises TypeError for invalid types and ValueError for invalid values or
    mismatches. Identifiers and action names are compared exactly.
    """
    if not isinstance(command, CommandEnvelope):
        raise TypeError("command must be a CommandEnvelope")
    _identifier(actor, "actor")
    _identifier(world, "world")
    _version(version, "version")
    if not isinstance(allowed_actions, (set, frozenset)):
        raise TypeError("allowed_actions must be a set or frozenset")
    for action in allowed_actions:
        _identifier(action, "allowed action")
    if command.actor != actor:
        raise ValueError("actor does not match")
    if command.world != world:
        raise ValueError("world does not match")
    if command.expected_version != version:
        raise ValueError("expected_version does not match")
    if command.action not in allowed_actions:
        raise ValueError("action is not allowed")
