"""Thin command-line presentation layer delegating execution to bootstrap.build_runner."""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path

from app.bootstrap import build_runner
from app.core.config import SimulationConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="naoh-sim",
        description="LLM-powered real-time & burst e-commerce simulator (Customer + Seller only).",
    )
    parser.add_argument("--base-url", default=None, help="Backend API v1 base URL")
    parser.add_argument("--llm-base-url", default=None, help="OpenAI-compatible LLM base URL")
    parser.add_argument("--llm-model", default=None, help="LLM model name")
    parser.add_argument("--mode", choices=("realtime", "burst"), default=None, help="Execution mode")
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
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    optional_map: dict[str, object] = {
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
    config = SimulationConfig(**{k: v for k, v in optional_map.items() if v is not None})  # type: ignore[arg-type]
    summary = build_runner(config).run()
    logging.getLogger("naoh-sim").info("Summary JSON:\n%s", json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if int(summary["errors"]) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
