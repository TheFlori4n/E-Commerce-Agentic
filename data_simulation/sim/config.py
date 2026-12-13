"""Immutable configuration for the LLM-powered real-time marketplace event simulator."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

DEFAULT_EVENT_WEIGHTS: dict[str, float] = {
    "browse_and_engage": 0.28,
    "place_and_progress_order": 0.26,
    "register_customer": 0.12,
    "post_review": 0.12,
    "shop_message": 0.08,
    "publish_product": 0.06,
    "restock_low_inventory": 0.05,
    "seller_application": 0.03,
}


def _env_first(*keys: str, default: str = "") -> str:
    for key in keys:
        val = os.getenv(key)
        if val:
            return val
    return default


def _env_bool(key: str, default: bool = False) -> bool:
    raw = os.getenv(key)
    return default if raw is None else raw.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class SimulationConfig:
    base_url: str = field(default_factory=lambda: _env_first("SIM_BACKEND_URL", "BACKEND_API_URL", default="http://127.0.0.1:8000/api/v1"))
    mode: Literal["realtime", "burst"] = field(default_factory=lambda: "burst" if os.getenv("SIM_MODE") == "burst" else "realtime")
    interval_min_seconds: float = field(default_factory=lambda: float(os.getenv("SIM_INTERVAL_MIN", "2.0")))
    interval_max_seconds: float = field(default_factory=lambda: float(os.getenv("SIM_INTERVAL_MAX", "8.0")))
    duration_seconds: float | None = None
    max_events: int | None = None
    seed: int = field(default_factory=lambda: int(os.getenv("SIM_SEED", "42")))
    dry_run: bool = field(default_factory=lambda: _env_bool("SIM_DRY_RUN", False))
    request_timeout_seconds: float = 15.0
    llm_api_base: str = field(default_factory=lambda: _env_first("SIM_LLM_API_BASE", "OPENAI_API_BASE", default="https://openrouter.ai/api/v1"))
    llm_api_key: str = field(default_factory=lambda: _env_first("SIM_LLM_API_KEY", "OPENAI_API_KEY", default=""))
    llm_model: str = field(default_factory=lambda: _env_first("SIM_LLM_MODEL", "OPENAI_MODEL", default="openai/gpt-4o-mini"))
    llm_timeout_seconds: float = 30.0
    seller_email: str = field(default_factory=lambda: os.getenv("SIM_SELLER_EMAIL", "mock.seller1@naoh.com"))
    seller_password: str = field(default_factory=lambda: os.getenv("SIM_SELLER_PASSWORD", "Password123!"))
    customer_password: str = field(default_factory=lambda: os.getenv("SIM_CUSTOMER_PASSWORD", "SimPass123!"))
    state_path: Path = field(default_factory=lambda: Path(os.getenv("SIM_STATE_PATH", str(Path(__file__).resolve().parent.parent / ".sim_state.json"))))
    event_weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_EVENT_WEIGHTS))

    def validate(self) -> None:
        if self.interval_min_seconds < 0 or self.interval_max_seconds < self.interval_min_seconds:
            raise ValueError("interval_max_seconds must be >= interval_min_seconds >= 0")
        if self.duration_seconds is not None and self.duration_seconds <= 0:
            raise ValueError("duration_seconds must be positive")
        if self.max_events is not None and self.max_events <= 0:
            raise ValueError("max_events must be positive")
        if not self.event_weights or sum(self.event_weights.values()) <= 0:
            raise ValueError("event_weights must have positive total weight")
        if not self.dry_run and not self.llm_api_key:
            raise ValueError("SIM_LLM_API_KEY (or OPENAI_API_KEY) is required when dry_run=False")
