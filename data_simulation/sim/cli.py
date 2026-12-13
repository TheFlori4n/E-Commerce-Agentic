"""Command-line interface for running NAOH LLM-powered real-time or burst simulations."""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path

from sim.config import SimulationConfig
from sim.runner import SimulationRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="naoh-sim",
        description="LLM-powered real-time & burst e-commerce simulator calling NAOH backend APIs.",
    )
    parser.add_argument("--base-url", default=None, help="Backend API v1 base URL (default from env or localhost:8000)")
    parser.add_argument("--llm-base-url", default=None, help="OpenAI-compatible LLM base URL (default SIM_LLM_API_BASE)")
    parser.add_argument("--llm-model", default=None, help="LLM model name (default SIM_LLM_MODEL)")
    parser.add_argument("--mode", choices=("realtime", "burst"), default=None, help="Execution mode (default SIM_MODE or realtime)")
    parser.add_argument("--interval-min", type=float, default=None, help="Min sleep seconds in realtime mode")
    parser.add_argument("--interval-max", type=float, default=None, help="Max sleep seconds in realtime mode")
    parser.add_argument("--duration", type=float, default=None, help="Stop after N seconds (optional)")
    parser.add_argument("--events", type=int, default=None, help="Stop after N events (default 25 for burst)")
    parser.add_argument("--seed", type=int, default=None, help="Deterministic RNG seed")
    parser.add_argument("--dry-run", action="store_true", default=None, help="Log planned events without calling LLM or backend")
    parser.add_argument("--state-file", type=Path, default=None, help="Override path to persistent state JSON")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    kwargs: dict[str, object] = {}
    optional_map = {
        "base_url": args.base_url,
        "llm_api_base": args.llm_base_url,
        "llm_model": args.llm_model,
        "mode": args.mode,
        "interval_min_seconds": args.interval_min,
        "interval_max_seconds": args.interval_max,
        "duration_seconds": args.duration,
        "max_events": args.events,
        "seed": args.seed,
        "dry_run": args.dry_run,
        "state_path": args.state_file,
    }
    for key, val in optional_map.items():
        if val is not None:
            kwargs[key] = val

    config = SimulationConfig(**kwargs)  # type: ignore[arg-type]
    summary = SimulationRunner(config).run()
    logging.getLogger("naoh-sim").info("Summary JSON:\n%s", json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if int(summary["errors"]) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
