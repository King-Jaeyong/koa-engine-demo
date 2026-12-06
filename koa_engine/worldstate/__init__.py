"""Immutable prototype topology with synthetic starting names and opaque IDs.

The twelve territory identifiers remain synthetic slots pending geographic design.
Identifiers are exact strings and unique across the whole state.
"""

from dataclasses import dataclass

from .synthetic_content import STARTING_CHARACTER_NAMES, STARTING_NATION_NAMES


def _identifier(value: str) -> None:
    if not isinstance(value, str):
        raise TypeError("identifier must be a string")
    if not value.strip():
        raise ValueError("identifier must be nonempty")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("identifier must be valid UTF-8") from exc


@dataclass(frozen=True)
class Nation:
    identifier: str
    name: str | None = None

    def __post_init__(self):
        _identifier(self.identifier)
        if self.name is not None:
            _identifier(self.name)


@dataclass(frozen=True)
class Territory:
    identifier: str
    nation_id: str

    def __post_init__(self):
        _identifier(self.identifier)
        _identifier(self.nation_id)


@dataclass(frozen=True)
class Character:
    identifier: str
    territory_id: str
    name: str | None = None

    def __post_init__(self):
        _identifier(self.identifier)
        _identifier(self.territory_id)
        if self.name is not None:
            _identifier(self.name)


@dataclass(frozen=True)
class WorldState:
    """A complete prototype fixture; input collections are defensively copied."""

    nations: tuple[Nation, ...]
    territories: tuple[Territory, ...]
    characters: tuple[Character, ...]

    def __post_init__(self):
        for field, cls, count in (("nations", Nation, 3),
                                  ("territories", Territory, 12),
                                  ("characters", Character, 50)):
            values = tuple(getattr(self, field))
            if len(values) != count:
                raise ValueError(f"{field} must contain exactly {count} entries")
            if any(type(value) is not cls for value in values):
                raise TypeError(f"{field} must contain {cls.__name__} entries")
            object.__setattr__(self, field, values)

        identifiers = [item.identifier for group in
                       (self.nations, self.territories, self.characters) for item in group]
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("identifiers must be unique across the world")
        for group in (self.nations, self.characters):
            names = [item.name for item in group if item.name is not None]
            if len(set(names)) != len(names):
                raise ValueError("approved names must be unique within each kind")
        nations = {nation.identifier for nation in self.nations}
        territories = {territory.identifier for territory in self.territories}
        if any(territory.nation_id not in nations for territory in self.territories):
            raise ValueError("territory references unknown nation")
        if any(character.territory_id not in territories for character in self.characters):
            raise ValueError("character references unknown territory")


def prototype_world() -> WorldState:
    """Return the deterministic demo fixture with synthetic starting names."""
    nations = tuple(Nation(f"fixture-nation-{i:02d}", name)
                    for i, name in enumerate(STARTING_NATION_NAMES, 1))
    territories = tuple(Territory(f"fixture-territory-{i:02d}",
                                  nations[(i - 1) % len(nations)].identifier)
                        for i in range(1, 13))
    characters = tuple(Character(f"fixture-character-{i:02d}",
                                 territories[(i - 1) % len(territories)].identifier,
                                 name)
                       for i, name in enumerate(STARTING_CHARACTER_NAMES, 1))
    return WorldState(nations, territories, characters)
