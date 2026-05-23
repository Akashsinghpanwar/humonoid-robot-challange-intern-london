#!/usr/bin/env python3
"""
LLM Agent in a Virtual World — entry point.

Usage examples:
    python main.py                          # default: key_door scenario
    python main.py --scenario multi_room
    python main.py --scenario maze --delay 0
    python main.py --scenario key_door --max-steps 60 --save-log
    python main.py --list
"""
import argparse
import sys
from pathlib import Path
from datetime import datetime


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run an LLM agent inside a 2-D virtual world.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--scenario", "-s",
        default="key_door",
        help="Scenario to run (default: key_door)",
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List available scenarios and exit",
    )
    parser.add_argument(
        "--delay", "-d",
        type=float,
        default=0.5,
        metavar="SECONDS",
        help="Pause between steps for readability (default: 0.5; use 0 for fast mode)",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=None,
        metavar="N",
        help="Override the scenario's default max-steps limit",
    )
    parser.add_argument(
        "--save-log",
        action="store_true",
        help="Save a JSON run log to logs/<scenario>_<timestamp>.json",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress Rich terminal rendering (useful for scripting)",
    )
    args = parser.parse_args()

    # ── Registry import (deferred so --list is fast) ───────────────────────
    from scenarios import REGISTRY

    if args.list:
        print("Available scenarios:")
        for name in REGISTRY:
            print(f"  {name}")
        sys.exit(0)

    if args.scenario not in REGISTRY:
        print(f"Unknown scenario '{args.scenario}'. "
              f"Available: {', '.join(REGISTRY)}")
        sys.exit(1)

    # ── Validate ANTHROPIC_API_KEY early ──────────────────────────────────
    import os
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY environment variable not set.")
        print("  Set it with:  export ANTHROPIC_API_KEY=sk-ant-...")
        sys.exit(1)

    # ── Build world ────────────────────────────────────────────────────────
    state, goal = REGISTRY[args.scenario]()

    if args.max_steps is not None:
        state.max_steps = args.max_steps

    # Maze: quick sanity check
    if args.scenario == "maze":
        from scenarios.maze import validate_solvable
        if not validate_solvable(state):
            print("ERROR: maze has no path from start to goal!")
            sys.exit(1)

    # ── Run ────────────────────────────────────────────────────────────────
    from harness import run

    log_path = None
    if args.save_log:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = Path("logs") / f"{args.scenario}_{ts}.json"

    run(
        state=state,
        goal=goal,
        scenario_name=args.scenario.replace("_", " ").title(),
        delay=args.delay,
        quiet=args.quiet,
        log_path=log_path,
    )


if __name__ == "__main__":
    main()
