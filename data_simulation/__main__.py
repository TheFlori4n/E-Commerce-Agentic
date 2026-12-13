"""Module entry point (`uv run python -m sim` or `uv run python data_simulation`)."""

from sim.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
