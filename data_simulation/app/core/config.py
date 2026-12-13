"""Immutable simulation configuration and behavior policies loaded from environment."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from app.domain.errors import MissingConfigError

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
class BehaviorPolicies:
    wishlist_probability: float = 0.65
    follow_shop_probability: float = 0.40
    add_to_cart_probability: float = 0.45
    order_cancel_probability: float = 0.10
    order_keep_pending_probability: float = 0.15
    seller_reply_probability: float = 0.80
    review_rating_weights: tuple[float, float, float] = (0.68, 0.24, 0.08)
    initial_variant_1_stock: int = 40
    initial_variant_2_stock: int = 35
    restock_delta: int = 40
    seller_fulfillment_steps: int = 3


@dataclass(frozen=True)
class SimulationConfig:
    base_url: str = field(
        default_factory=lambda: _env_first(
            "SIM_BACKEND_URL", "BACKEND_API_URL", default="http://127.0.0.1:8000/api/v1"
        )
    )
    mode: Literal["realtime", "burst"] = field(
        default_factory=lambda: "burst" if os.getenv("SIM_MODE") == "burst" else "realtime"
    )
    interval_min_seconds: float = field(default_factory=lambda: float(os.getenv("SIM_INTERVAL_MIN", "2.0")))
    interval_max_seconds: float = field(default_factory=lambda: float(os.getenv("SIM_INTERVAL_MAX", "8.0")))
    duration_seconds: float | None = None
    max_events: int | None = None
    seed: int = field(default_factory=lambda: int(os.getenv("SIM_SEED", "42")))
    dry_run: bool = field(default_factory=lambda: _env_bool("SIM_DRY_RUN", False))
    request_timeout_seconds: float = 15.0
    llm_api_base: str = field(
        default_factory=lambda: _env_first(
            "SIM_LLM_API_BASE", "OPENAI_API_BASE", default="https://openrouter.ai/api/v1"
        )
    )
    llm_api_key: str = field(default_factory=lambda: _env_first("SIM_LLM_API_KEY", "OPENAI_API_KEY", default=""))
    llm_model: str = field(
        default_factory=lambda: _env_first("SIM_LLM_MODEL", "OPENAI_MODEL", default="openai/gpt-4o-mini")
    )
    llm_timeout_seconds: float = 30.0
    seller_email: str = field(default_factory=lambda: os.getenv("SIM_SELLER_EMAIL", "mock.seller1@naoh.com"))
    seller_password: str = field(default_factory=lambda: os.getenv("SIM_SELLER_PASSWORD", "Password123!"))
    customer_password: str = field(default_factory=lambda: os.getenv("SIM_CUSTOMER_PASSWORD", "SimPass123!"))
    state_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("SIM_STATE_PATH", str(Path(__file__).resolve().parent.parent.parent / ".sim_state.json"))
        )
    )
    event_weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_EVENT_WEIGHTS))
    policies: BehaviorPolicies = field(default_factory=BehaviorPolicies)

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
            raise MissingConfigError("SIM_LLM_API_KEY (or OPENAI_API_KEY) is required when dry_run=False")
