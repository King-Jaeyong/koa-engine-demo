"""Deterministic, domain-separated random blocks for simulation.

Version 1 computes SHA-256 over the ASCII prefix
``kingdom-of-ashes:random-stream:v1\x00``, followed by seed, domain,
entity and event in that order. Each is exact UTF-8 text preceded by its
byte length as an unsigned 64-bit big-endian integer. The final field is
an unsigned 64-bit big-endian counter. No text normalization is performed.
The 32-byte digest is the random block; integer draws interpret it as an
unsigned big-endian number. The scheme is deterministic, not secret.

Counters belong to callers: using an explicit counter permits replay and
ensures that draws in one stream do not advance any other stream.
"""

from dataclasses import dataclass
import hashlib


_PREFIX = b"kingdom-of-ashes:random-stream:v1\x00"
_MAX_COUNTER = (1 << 64) - 1


def _text(value: str, name: str) -> bytes:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if not value.strip():
        raise ValueError(f"{name} must be nonempty")
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{name} must be valid UTF-8 text") from exc
    if len(encoded) > _MAX_COUNTER:
        raise ValueError(f"{name} is too long")
    return encoded


@dataclass(frozen=True)
class RandomStream:
    """A reproducible stream identified by four exact, nonblank strings."""

    seed: str
    domain: str
    entity: str
    event: str

    def __post_init__(self) -> None:
        for name in ("seed", "domain", "entity", "event"):
            _text(getattr(self, name), name)

    def block(self, counter: int) -> bytes:
        """Return the 32-byte block at counter, without changing state."""
        if type(counter) is not int:
            raise TypeError("counter must be an integer")
        if not 0 <= counter <= _MAX_COUNTER:
            raise ValueError("counter must be between 0 and 2**64 - 1")
        digest = hashlib.sha256(_PREFIX)
        for name in ("seed", "domain", "entity", "event"):
            part = _text(getattr(self, name), name)
            digest.update(len(part).to_bytes(8, "big"))
            digest.update(part)
        digest.update(counter.to_bytes(8, "big"))
        return digest.digest()

    def integer(self, counter: int) -> int:
        """Return the block as an unsigned integer in [0, 2**256)."""
        return int.from_bytes(self.block(counter), "big")
