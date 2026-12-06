"""Run a small synthetic world for N months and print a monthly summary.

    python -m koa_engine.demo --seed demo-seed --months 12

Every run with the same seed produces the same month digests. The demo then
replays the recorded decisions and checks that the replay reproduces every
month exactly.
"""

import argparse
import collections
import sys

from koa_engine.worldautonomy import AutonomousWorld


def run(seed: str, months: int, world_id: str = "demo-world", out=sys.stdout,
        every: int = 1) -> AutonomousWorld:
    world = AutonomousWorld(world_id, seed)
    print(f"world={world_id} seed={seed} nations={len(world.world.nations)} "
          f"territories={len(world.world.territories)} named_npcs={len(world.actors)} "
          f"population={world.total_population}", file=out)
    print(f"{'month':>5} {'date':>10} {'recover':>7} {'social':>6} {'practice':>8} "
          f"{'deaths':>6} {'promoted':>8}  digest", file=out)
    for _ in range(months):
        record = world.advance(world.clock.version)
        if record.version % every and record.version != months:
            continue
        counts = collections.Counter(d.action for d in record.decisions)
        date = f"{record.date.year:04d}-{record.date.month:02d}"
        print(f"{record.version:>5} {date:>10} {counts['recover']:>7} {counts['socialize']:>6} "
              f"{counts['practice']:>8} {len(record.deceased):>6} {len(record.promoted):>8}  "
              f"{record.state_digest[:16]}", file=out)
    replay = AutonomousWorld.replay(world_id, seed, world.months)
    ok = replay.months == world.months and replay.actors == world.actors
    print(f"replay_reproduces={ok} final_population={world.total_population} "
          f"relations={len(world.relations)}", file=out)
    if not ok:
        raise SystemExit("replay mismatch")
    return world


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", default="demo-seed")
    parser.add_argument("--months", type=int, default=12)
    parser.add_argument("--every", type=int, default=1,
                        help="print one row every N months (e.g. 120 for a 1200-month run)")
    args = parser.parse_args(argv)
    if args.months < 1 or args.every < 1:
        parser.error("--months and --every must be >= 1")
    run(args.seed, args.months, every=args.every)


if __name__ == "__main__":
    main()
