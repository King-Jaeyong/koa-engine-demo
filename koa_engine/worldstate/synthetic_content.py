"""Synthetic starting content for the public demo world.

All names are generic placeholders created for this demo. They are not taken
from any game, book or other published work.
"""

STARTING_NATION_NAMES = ("Northmark", "Saltreach", "Emberfall")
_PREFIXES = ("Ar", "Bel", "Cal", "Dor", "El", "Fen", "Gal", "Har", "Is", "Jun")
_SUFFIXES = ("en", "ia", "or", "us", "eth")
STARTING_CHARACTER_NAMES = tuple(
    f"{_PREFIXES[i % 10]}{_SUFFIXES[i // 10]}-{i + 1:04d}" for i in range(50)
)
CANONICAL_PERSONALITY_SEED = "demo-seed"

__all__ = [
    "CANONICAL_PERSONALITY_SEED",
    "STARTING_CHARACTER_NAMES",
    "STARTING_NATION_NAMES",
]
