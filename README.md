# koa-engine-demo

A deterministic, replayable **turn-based world simulation engine** in pure Python (standard library only). It is the engine core of a private strategy game project, published with a synthetic demo world.

- Immutable world fixture: 3 nations, 12 territories, 50 named NPCs plus unnamed residents per territory and species
- Monthly turns with optimistic versioning (`advance(expected_version)` rejects stale writers)
- NPC autonomy: each month every named NPC chooses `recover`, `socialize` or `practice` from fatigue and personality values; ageing, death and promotion of unnamed residents keep the cast at 50
- Every month is committed atomically and sealed with a SHA-256 state digest
- **Replay**: re-running recorded decisions must reproduce every digest, so any tampering or nondeterminism is caught

## Quick start

Requires Python 3.10+.

```bash
python -m koa_engine.demo --months 12
python -m koa_engine.demo --months 1200 --every 120     # 100 in-game years
```

```
world=demo-world seed=demo-seed nations=3 territories=12 named_npcs=50 population=1970
month       date recover social practice deaths promoted  digest
    1    0842-02       0     25       25      0        0  72016c9f7b3306ff
  ...
replay_reproduces=True final_population=1970 relations=25
```

## Tests

```bash
python -m unittest discover -s tests -t .           # unit tests, stdlib only
pip install -r requirements-dev.txt && pytest -q    # adds Hypothesis property tests
```

## Layout

| Package | Role |
|---|---|
| `koa_engine.time` | in-game calendar (`GameDate`) |
| `koa_engine.turn`, `worldclock` | versioned monthly clock |
| `koa_engine.randomness` | seeded, reproducible randomness |
| `koa_engine.commands`, `events` | command envelopes and validated events |
| `koa_engine.worldstate` | immutable world fixture (synthetic content) |
| `koa_engine.worldautonomy` | NPC decisions, ageing, succession, digests, replay |
| `koa_engine.worldhistory`, `worldsimulation`, `worldquery` | event history, monthly simulation, read-only queries |
| `koa_engine.demo` | CLI demo |

## Not included

Game content and lore, economy/diplomacy/military systems, persistence and server infrastructure, API and web UI, and all art or audio. Names in the demo world are generic placeholders.

## License

MIT
