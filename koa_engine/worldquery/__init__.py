"""Read-only queries over an immutable prototype world.

Results are ordered by the exact identifier using Python's string ordering.
Identifiers are opaque: they are never trimmed, normalized, or case-folded.
Malformed identifiers raise TypeError or ValueError; well-formed identifiers
that do not identify the requested kind of object raise KeyError.
"""

from koa_engine.worldstate import WorldState, _identifier


class WorldQuery:
    """Internal, read-only view of one complete prototype world."""

    def __init__(self, world: WorldState):
        if not isinstance(world, WorldState):
            raise TypeError("world must be a WorldState")
        self._nations = tuple(sorted(world.nations, key=lambda item: item.identifier))
        self._territories = tuple(sorted(world.territories, key=lambda item: item.identifier))
        self._characters = tuple(sorted(world.characters, key=lambda item: item.identifier))

    @staticmethod
    def _get(items, identifier):
        _identifier(identifier)
        for item in items:
            if item.identifier == identifier:
                return item
        raise KeyError(identifier)

    def nation(self, identifier):
        return self._get(self._nations, identifier)

    def territory(self, identifier):
        return self._get(self._territories, identifier)

    def character(self, identifier):
        return self._get(self._characters, identifier)

    def nations(self):
        return self._nations

    def territories(self, nation_id=None):
        if nation_id is None:
            return self._territories
        self.nation(nation_id)
        return tuple(item for item in self._territories if item.nation_id == nation_id)

    def characters(self, territory_id=None):
        if territory_id is None:
            return self._characters
        self.territory(territory_id)
        return tuple(item for item in self._characters if item.territory_id == territory_id)


from .autonomy import AutonomyQuery

__all__ = ["AutonomyQuery", "WorldQuery"]
