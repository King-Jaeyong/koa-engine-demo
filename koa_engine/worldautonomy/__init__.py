"""Deterministic NPC world using synthetic starting content and basic rules."""
import hashlib
import json
from dataclasses import asdict, dataclass, replace

from koa_engine.commands import CommandEnvelope, validate_command
from koa_engine.time import GameDate
from koa_engine.worldclock import advance_clock, initial_clock
from koa_engine.worldstate import prototype_world
from koa_engine.worldstate.synthetic_content import CANONICAL_PERSONALITY_SEED

from .rules import (
    ADULT_AGES,
    FATIGUE_RECOVERY_THRESHOLD,
    LIFESPAN_YEARS,
    MAX_STAT,
    PRACTICE_FATIGUE_GAIN,
    PRACTICE_GAIN,
    RECOVERY_FATIGUE_REDUCTION,
    RULESET_VERSION,
    SOCIAL_FAMILIARITY_GAIN,
    SOCIAL_FATIGUE_GAIN,
)

SPECIES = ("human", "elf", "dwarf", "orc", "beastkin", "demon", "draconian", "spirit")
CREATED_STATS = ("STR", "VIT", "AGI", "LEA", "INT", "MAG", "POL", "CHA", "PER", "WIL")
PREFIXES = ("Ar", "Bel", "Cal", "Dor", "El", "Fen", "Gal", "Har", "Is", "Jun")
SUFFIXES = ("en", "ia", "or", "us", "eth")
ACTIONS = frozenset(("recover", "socialize", "practice"))


def _score(seed, identifier, domain, index, modulus):
    data = f"{seed}|{identifier}|{domain}|{index}".encode()
    return int.from_bytes(hashlib.sha256(data).digest()[:4], "big") % modulus


def _name(number):
    index = number - 1
    return f"{PREFIXES[index % 10]}{SUFFIXES[(index // 10) % 5]}-{number:04d}"


@dataclass(frozen=True)
class Actor:
    identifier: str
    name: str
    territory_id: str
    species: str
    age_months: int
    lifespan_months: int
    fatigue: int
    practice: int
    goal: str
    traits: tuple[int, ...]
    values: tuple[int, ...]
    stats: tuple[int, ...] = ()
    aging_immune: bool = False

    def __post_init__(self):
        if not self.identifier or not self.name or not self.territory_id:
            raise ValueError("actor identity, name and territory required")
        if self.species not in SPECIES or self.goal not in ("mastery", "community"):
            raise ValueError("unknown species or goal")
        if self.age_months < 0 or (not self.aging_immune and
                                  self.age_months >= self.lifespan_months):
            raise ValueError("actor must be alive")
        if not (0 <= self.fatigue <= MAX_STAT and 0 <= self.practice <= MAX_STAT):
            raise ValueError("stat outside range")
        if len(self.traits) != 8 or any(not -100 <= x <= 100 for x in self.traits):
            raise ValueError("invalid traits")
        if len(self.values) != 12 or any(not 0 <= x <= 100 for x in self.values):
            raise ValueError("invalid values")
        if self.stats and (len(self.stats) != 10 or
                           any(type(x) is not int or not 20 <= x <= 100 for x in self.stats) or
                           sum(self.stats) != 320):
            raise ValueError("invalid created-character stats")


@dataclass(frozen=True)
class Decision:
    actor_id: str
    action: str
    target_id: str | None = None


@dataclass(frozen=True)
class MonthRecord:
    version: int
    date: GameDate
    decisions: tuple[Decision, ...]
    deceased: tuple[str, ...]
    promoted: tuple[str, ...]
    state_digest: str
    succession: tuple[str, str] | None = None


@dataclass(frozen=True)
class AutonomyReport:
    months: int
    decisions: int
    deaths: int
    promotions: int
    initial_population: int
    final_population: int
    final_named: int
    final_date: GameDate
    final_version: int
    scope: str = "Basic NPC autonomy rules only; not a complete game"


class AutonomousWorld:
    """One in-memory official writer with atomic month staging."""

    def __init__(self, world_id, seed="demo-seed"):
        if not isinstance(world_id, str) or not world_id.strip():
            raise ValueError("world_id required")
        if not isinstance(seed, str) or not seed:
            raise ValueError("seed required")
        self.world_id, self.seed = world_id, seed
        self.world, self.clock = prototype_world(), initial_clock()
        self._actors, self._relations, self._months = {}, {}, []
        self._unnamed = {(territory.identifier, species): 20
                         for territory in self.world.territories for species in SPECIES}
        self._sequence, self._deaths = 51, 0
        self.creation = None
        self.family = None
        self.immortal_player_id = None
        self.economic_enabled = False
        self.political_enabled = False
        self.military_enabled = False
        for number, character in enumerate(self.world.characters, 1):
            species = SPECIES[(number - 1) % len(SPECIES)]
            actor = self._new_actor(number, character.territory_id, species,
                                    character.identifier, character.name,
                                    CANONICAL_PERSONALITY_SEED)
            self._actors[actor.identifier] = actor
        self._initial_population = self.total_population

    def _new_actor(self, number, territory_id, species, identifier=None,
                   name=None, content_seed=None):
        if identifier is None:
            identifier = f"fixture-character-{number:02d}"
        seed = self.seed if content_seed is None else content_seed
        traits = tuple(_score(seed, identifier, "trait", i, 201) - 100
                       for i in range(8))
        values = tuple(_score(seed, identifier, "value", i, 101)
                       for i in range(12))
        goal = "mastery" if values[6] >= values[10] else "community"
        index = SPECIES.index(species)
        return Actor(identifier, name if name is not None else _name(number),
                     territory_id, species, ADULT_AGES[index] * 12,
                     LIFESPAN_YEARS[index] * 12, 0, 0, goal, traits, values)

    def add_created_player(self, creation):
        """Promote named adults at genesis without inventing official families."""
        if self.clock.version != 0 or self.creation is not None:
            raise ValueError("creation is only allowed once at genesis")
        required = {"name", "species", "territory_id", "stats"}
        if type(creation) is not dict or not required <= set(creation) or (
                set(creation) - required - {"age_years", "heir"}):
            raise ValueError("invalid creation fields")
        name, species = creation["name"], creation["species"]
        territory_id, stats = creation["territory_id"], creation["stats"]
        if (type(name) is not str or not name.strip() or name != name.strip()
                or len(name) > 40 or species not in SPECIES
                or type(territory_id) is not str
                or territory_id not in {item.identifier for item in self.world.territories}
                or type(stats) is not dict or set(stats) != set(CREATED_STATS)):
            raise ValueError("invalid created character")
        ordered = tuple(stats[key] for key in CREATED_STATS)
        if (any(type(value) is not int or not 20 <= value <= 100 for value in ordered)
                or sum(ordered) != 320):
            raise ValueError("120 allocated points required")
        species_index = SPECIES.index(species)
        age = creation.get("age_years", ADULT_AGES[species_index])
        if type(age) is not int or not ADULT_AGES[species_index] <= age < LIFESPAN_YEARS[species_index]:
            raise ValueError("invalid created player age")
        heir = creation.get("heir")
        heir_name = heir_age = None
        if heir is not None:
            if (type(heir) is not dict or set(heir) != {"name", "age_years"}
                    or type(heir["name"]) is not str or not heir["name"].strip()
                    or heir["name"] != heir["name"].strip()
                    or len(heir["name"]) > 40 or heir["name"] == name
                    or type(heir["age_years"]) is not int):
                raise ValueError("invalid legal heir")
            heir_name, heir_age = heir["name"], heir["age_years"]
            if not ADULT_AGES[species_index] <= heir_age <= age - 16:
                raise ValueError("heir must be an adult descendant with plausible age")
        cell = (territory_id, species)
        needed = 2 if heir is not None else 1
        if self._unnamed[cell] < needed:
            raise ValueError("not enough unnamed adults available")
        actor = self._new_actor(0, territory_id, species, "player-created", name)
        actor = replace(actor, age_months=age * 12, stats=ordered)
        self._unnamed[cell] -= needed
        self._actors[actor.identifier] = actor
        self.creation = {"name": name, "species": species, "territory_id": territory_id,
                         "stats": {key: stats[key] for key in CREATED_STATS}}
        if "age_years" in creation:
            self.creation["age_years"] = age
        if heir is not None:
            successor = self._new_actor(0, territory_id, species,
                                        "player-heir-1", heir_name)
            successor = replace(successor, age_months=heir_age * 12)
            self._actors[successor.identifier] = successor
            self.family = {"head_id": actor.identifier,
                           "legal_heir_id": successor.identifier,
                           "relation": "legal_parent_child"}
            self.creation["heir"] = {"name": heir_name, "age_years": heir_age}
        return actor

    @property
    def actors(self):
        return tuple(self._actors[key] for key in sorted(self._actors))

    @property
    def months(self):
        return tuple(self._months)

    @property
    def deaths(self):
        return self._deaths

    @property
    def unnamed_population(self):
        """Immutable (territory ID, species, count) cells for read-only views."""
        return tuple((territory, species, count)
                     for (territory, species), count in sorted(self._unnamed.items()))

    def _apply_military_losses(self, losses):
        """Remove unnamed residents killed before the month's world step."""
        if type(losses) is not dict or any(
                type(territory_id) is not str or type(count) is not int or count < 0
                for territory_id, count in losses.items()):
            raise ValueError("invalid military losses")
        territory_ids = {item.identifier for item in self.world.territories}
        if set(losses) - territory_ids:
            raise ValueError("unknown loss territory")
        staged = dict(self._unnamed)
        for territory_id, count in sorted(losses.items()):
            remaining = count
            for cell in sorted(staged):
                if cell[0] == territory_id and remaining:
                    taken = min(staged[cell], remaining)
                    staged[cell] -= taken
                    remaining -= taken
            if remaining:
                raise ValueError("military losses exceed unnamed residents")
        self._unnamed = staged
        self._deaths += sum(losses.values())

    @property
    def total_population(self):
        return sum(self._unnamed.values()) + len(self._actors)

    @property
    def relations(self):
        return tuple((actor, target, score)
                     for (actor, target), score in sorted(self._relations.items()))

    def actor(self, identifier):
        return self._actors[identifier]

    def _choose(self, actor, current):
        if actor.fatigue >= FATIGUE_RECOVERY_THRESHOLD:
            return Decision(actor.identifier, "recover")
        if actor.goal == "community":
            targets = sorted(other.identifier for other in current.values()
                             if other.identifier != actor.identifier and
                             other.territory_id == actor.territory_id)
            if targets:
                return Decision(actor.identifier, "socialize", targets[0])
        return Decision(actor.identifier, "practice")

    @staticmethod
    def _digest(actors, unnamed, relations, clock, deaths, family=None):
        payload = {
            "ruleset": RULESET_VERSION,
            "date": (clock.date.year, clock.date.month, clock.date.day),
            "version": clock.version,
            "actors": [{k: v for k, v in asdict(actors[key]).items()
                        if (k != "stats" or v) and (k != "aging_immune" or v)}
                       for key in sorted(actors)],
            "unnamed": [(territory, species, count)
                        for (territory, species), count in sorted(unnamed.items())],
            "relations": [(actor, target, score)
                          for (actor, target), score in sorted(relations.items())],
            "deaths": deaths,
        }
        if family is not None:
            payload["family"] = family
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def planned_decisions(self):
        """Return this month's ordered autonomous choices without changing state."""
        current = self._actors
        return tuple(self._choose(current[key], current) for key in sorted(current))

    def advance(self, expected_version, decisions=None):
        """Apply one full month or raise without modifying official state."""
        next_clock = advance_clock(self.clock, expected_version)
        current = self._actors
        if decisions is None:
            decisions = self.planned_decisions()
        else:
            decisions = tuple(decisions)
        if any(type(decision) is not Decision for decision in decisions):
            raise TypeError("decisions must contain Decision")
        if (len(decisions) != len(current) or
                tuple(decision.actor_id for decision in decisions) != tuple(sorted(current))):
            raise ValueError("exactly one ordered decision per living actor required")
        staged, relations = dict(current), dict(self._relations)
        for decision in decisions:
            actor = current[decision.actor_id]
            envelope = CommandEnvelope(
                f"{self.world_id}:{self.clock.version}:{actor.identifier}",
                actor.identifier, self.world_id, self.clock.version, decision.action)
            allowed_actions = ACTIONS
            if self.economic_enabled:
                allowed_actions = allowed_actions | {"economic"}
            if self.political_enabled:
                allowed_actions = allowed_actions | {"political"}
            if self.military_enabled:
                allowed_actions = allowed_actions | {"military"}
            validate_command(envelope, actor.identifier, self.world_id,
                             self.clock.version, allowed_actions)
            if decision.action == "recover":
                if decision.target_id is not None:
                    raise ValueError("recover has no target")
                staged[actor.identifier] = replace(
                    actor, fatigue=max(0, actor.fatigue - RECOVERY_FATIGUE_REDUCTION))
            elif decision.action == "practice":
                if decision.target_id is not None:
                    raise ValueError("practice has no target")
                staged[actor.identifier] = replace(
                    actor, practice=min(MAX_STAT, actor.practice + PRACTICE_GAIN),
                    fatigue=min(MAX_STAT, actor.fatigue + PRACTICE_FATIGUE_GAIN))
            elif decision.action in ("economic", "political", "military"):
                if decision.target_id is not None:
                    raise ValueError("external action has no social target")
            elif decision.action == "socialize":
                target = current.get(decision.target_id)
                if (target is None or target.identifier == actor.identifier or
                        target.territory_id != actor.territory_id):
                    raise ValueError("social target must be another living co-resident")
                pair = (actor.identifier, target.identifier)
                relations[pair] = min(
                    MAX_STAT, relations.get(pair, 0) + SOCIAL_FAMILIARITY_GAIN)
                staged[actor.identifier] = replace(
                    actor, fatigue=min(MAX_STAT, actor.fatigue + SOCIAL_FATIGUE_GAIN))
        unnamed = dict(self._unnamed)
        deceased, promoted = [], []
        sequence = self._sequence
        for identifier in sorted(current):
            actor = staged[identifier]
            age = actor.age_months + 1
            if age < actor.lifespan_months or identifier == self.immortal_player_id:
                staged[identifier] = replace(
                    actor, age_months=age,
                    aging_immune=actor.aging_immune or age >= actor.lifespan_months)
                continue
            deceased.append(identifier)
            del staged[identifier]
            cell = (actor.territory_id, actor.species)
            if unnamed[cell] < 1:
                raise ValueError("no unnamed adult available for promotion")
            unnamed[cell] -= 1
            replacement = self._new_actor(sequence, actor.territory_id, actor.species)
            if replacement.identifier in staged:
                raise ValueError("promoted identifier already exists")
            sequence += 1
            staged[replacement.identifier] = replacement
            promoted.append(replacement.identifier)
        family = dict(self.family) if self.family is not None else None
        succession = None
        if family is not None and family["head_id"] in deceased:
            old_head = family["head_id"]
            heir = family["legal_heir_id"]
            family["head_id"] = heir if heir in staged else None
            family["legal_heir_id"] = None
            if family["head_id"] is not None:
                succession = (old_head, family["head_id"])
        digest = self._digest(staged, unnamed, relations, next_clock,
                              self._deaths + len(deceased), family)
        record = MonthRecord(next_clock.version, next_clock.date, decisions,
                             tuple(deceased), tuple(promoted), digest, succession)
        self._actors, self._unnamed, self._relations = staged, unnamed, relations
        self.family = family
        self._sequence, self._deaths = sequence, self._deaths + len(deceased)
        self.clock = next_clock
        self._months.append(record)
        return record

    @classmethod
    def replay(cls, world_id, seed, months, creation=None, immortal_player_id=None,
               economic_enabled=False, political_enabled=False,
               military_enabled=False, military_battles=()):
        simulation = cls(world_id, seed)
        simulation.economic_enabled = economic_enabled
        simulation.political_enabled = political_enabled
        simulation.military_enabled = military_enabled
        if creation is not None:
            simulation.add_created_player(creation)
        if immortal_player_id is not None:
            simulation.actor(immortal_player_id)
            simulation.immortal_player_id = immortal_player_id
        battles = {}
        for event in military_battles:
            if type(event) is not dict or event.get("kind") != "battle":
                raise ValueError("invalid battle replay event")
            version = event.get("version")
            if type(version) is not int or version in battles:
                raise ValueError("duplicate battle month")
            battles[version] = event
        for expected in months:
            battle = battles.pop(expected.version, None)
            if battle is not None:
                simulation._apply_military_losses({
                    battle["source_territory_id"]: battle["attacker_loss"],
                    battle["target_territory_id"]: battle["defender_loss"]})
            if type(expected) is not MonthRecord:
                raise TypeError("months must contain MonthRecord")
            actual = simulation.advance(simulation.clock.version, expected.decisions)
            if actual != expected:
                raise ValueError("recorded month does not reproduce")
        if battles:
            raise ValueError("battle outside recorded months")
        return simulation


def validate_autonomous_prototype(world_id="demo-validation", seed="demo-seed"):
    """Independent 100-year runs plus recorded-decision replay."""
    first, second = AutonomousWorld(world_id, seed), AutonomousWorld(world_id, seed)
    initial = {character.identifier: character.territory_id
               for character in first.world.characters}
    if {actor.identifier: actor.territory_id for actor in first.actors} != initial:
        raise ValueError("autonomous actors do not match the world fixture")
    for version in range(1200):
        one, two = first.advance(version), second.advance(version)
        if one != two:
            raise ValueError(f"independent runs differ at month {version + 1}")
        if (len(first.actors) != 50 or len({actor.name for actor in first.actors}) != 50
                or first.total_population != first._initial_population - first.deaths):
            raise ValueError(f"population or name invariant failed at month {version + 1}")
    replay = AutonomousWorld.replay(world_id, seed, first.months)
    if (replay.months != first.months or replay.actors != first.actors
            or replay.relations != first.relations
            or replay.total_population != first.total_population):
        raise ValueError("recorded replay differs")
    return AutonomyReport(
        1200, sum(len(month.decisions) for month in first.months),
        first.deaths, sum(len(month.promoted) for month in first.months),
        first._initial_population, first.total_population, len(first.actors),
        first.clock.date, first.clock.version)


__all__ = [
    "Actor",
    "AutonomousWorld",
    "AutonomyReport",
    "Decision",
    "MonthRecord",
    "validate_autonomous_prototype",
]
