"""Immutable read snapshot of the state-changing M2 prototype."""
from koa_engine.worldautonomy import AutonomousWorld
from koa_engine.worldstate import _identifier

from . import WorldQuery


class AutonomyQuery:
    """Capture one version; later advances cannot change these results."""

    def __init__(self, simulation):
        if not isinstance(simulation, AutonomousWorld):
            raise TypeError("simulation must be an AutonomousWorld")
        self._static = WorldQuery(simulation.world)
        self._actors = simulation.actors
        self._relations = simulation.relations
        self.date = simulation.clock.date
        self.version = simulation.clock.version
        self.total_population = simulation.total_population

    def nations(self):
        return self._static.nations()

    def territories(self, nation_id=None):
        return self._static.territories(nation_id)

    def actors(self, territory_id=None):
        if territory_id is None:
            return self._actors
        self._static.territory(territory_id)
        return tuple(actor for actor in self._actors
                     if actor.territory_id == territory_id)

    def actor(self, identifier):
        _identifier(identifier)
        for actor in self._actors:
            if actor.identifier == identifier:
                return actor
        raise KeyError(identifier)

    def relationships(self, actor_id=None):
        if actor_id is None:
            return self._relations
        self.actor(actor_id)
        return tuple(item for item in self._relations if item[0] == actor_id)
