"""Pure monthly turn advancement; simulation stages are not implemented."""

from dataclasses import dataclass

from koa_engine.time import GameDate


@dataclass(frozen=True)
class TurnState:
    """The date and non-negative version of a turn."""

    date: GameDate
    version: int

    def __post_init__(self):
        if not isinstance(self.date, GameDate):
            raise TypeError("date must be a GameDate")
        _validate_version(self.version, "version")


def _validate_version(version: int, name: str) -> None:
    if type(version) is not int:
        raise TypeError(f"{name} must be an integer")
    if version < 0:
        raise ValueError(f"{name} must be non-negative")


def advance_month(state: TurnState, expected_version: int) -> TurnState:
    """Return the next monthly state if its version matches the expectation."""
    if not isinstance(state, TurnState):
        raise TypeError("state must be a TurnState")
    _validate_version(expected_version, "expected_version")
    if expected_version != state.version:
        raise ValueError("expected_version does not match state version")
    return TurnState(state.date.add_months(1), state.version + 1)
