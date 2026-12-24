"""JSON file repository implementing the StateRepository port."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from app.domain.models import CustomerAccount, SimulationState

logger = logging.getLogger(__name__)


class JsonFileStateRepository:
    """Persists SimulationState to a local JSON file (tokens are never persisted)."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> SimulationState:
        if not self._path.exists():
            return SimulationState()
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not load simulation state %s: %s", self._path, exc)
            return SimulationState()
        customers = [
            CustomerAccount(
                email=item["email"],
                full_name=item["full_name"],
                password=item["password"],
                cohort_category_num=int(item.get("cohort_category_num", 1)),
                address_id=item.get("address_id"),
            )
            for item in raw.get("customers", [])
        ]
        return SimulationState(
            customers=customers,
            published_product_names=list(raw.get("published_product_names", [])),
            seller_applied_emails=set(raw.get("seller_applied_emails", [])),
            event_counts=dict(raw.get("event_counts", {})),
        )

    def save(self, state: SimulationState) -> None:
        payload = {
            "customers": [
                {
                    "email": c.email,
                    "full_name": c.full_name,
                    "password": c.password,
                    "cohort_category_num": c.cohort_category_num,
                    "address_id": c.address_id,
                }
                for c in state.customers
            ],
            "published_product_names": state.published_product_names[-200:],
            "seller_applied_emails": sorted(state.seller_applied_emails),
            "event_counts": state.event_counts,
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
