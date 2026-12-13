"""Persistent local state for simulated accounts, tokens, and LLM-generated products."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class SimCustomer:
    email: str
    full_name: str
    password: str
    cohort_category_num: int
    address_id: str | None = None
    access_token: str | None = None


@dataclass
class SimState:
    customers: list[SimCustomer] = field(default_factory=list)
    published_product_names: list[str] = field(default_factory=list)
    seller_applied_emails: list[str] = field(default_factory=list)
    event_counts: dict[str, int] = field(default_factory=dict)
    seller_tokens: dict[str, str] = field(default_factory=dict)

    def record_event(self, name: str) -> None:
        self.event_counts[name] = self.event_counts.get(name, 0) + 1

    def save(self, path: Path) -> None:
        payload = {
            "customers": [
                {
                    "email": c.email,
                    "full_name": c.full_name,
                    "password": c.password,
                    "cohort_category_num": c.cohort_category_num,
                    "address_id": c.address_id,
                }
                for c in self.customers
            ],
            "published_product_names": self.published_product_names[-200:],
            "seller_applied_emails": sorted(set(self.seller_applied_emails)),
            "event_counts": self.event_counts,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> SimState:
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not load simulation state %s: %s", path, exc)
            return cls()
        customers = [
            SimCustomer(
                email=item["email"],
                full_name=item["full_name"],
                password=item["password"],
                cohort_category_num=int(item.get("cohort_category_num", 1)),
                address_id=item.get("address_id"),
            )
            for item in raw.get("customers", [])
        ]
        return cls(
            customers=customers,
            published_product_names=list(raw.get("published_product_names", [])),
            seller_applied_emails=list(raw.get("seller_applied_emails", [])),
            event_counts=dict(raw.get("event_counts", {})),
        )

    def summary_dict(self) -> dict[str, object]:
        return {
            "total_simulated_customers": len(self.customers),
            "published_llm_products": len(self.published_product_names),
            "event_counts": dict(self.event_counts),
        }
