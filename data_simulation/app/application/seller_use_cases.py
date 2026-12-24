"""Seller catalog, inventory, and onboarding simulation use cases (no admin actions)."""

from __future__ import annotations

import random
from uuid import uuid4

from app.application.ports import ContentGenerator, MarketplaceGateway
from app.application.session_manager import SessionManager
from app.core.config import BehaviorPolicies
from app.domain.models import EventResult, SimulationState
from app.domain.taxonomy import CATEGORIES, SHOP_DIRECTORY


class PublishProductUseCase:
    name = "publish_product"

    def __init__(
        self,
        gateway: MarketplaceGateway,
        content_gen: ContentGenerator,
        sessions: SessionManager,
        state: SimulationState,
        policies: BehaviorPolicies,
        rng: random.Random,
    ) -> None:
        self._gateway = gateway
        self._content_gen = content_gen
        self._sessions = sessions
        self._state = state
        self._policies = policies
        self._rng = rng

    def execute(self, *, dry_run: bool = False) -> EventResult:
        category = CATEGORIES[self._rng.randint(1, len(CATEGORIES))]
        if dry_run:
            return EventResult(self.name, f"[dry-run] LLM product for '{category.name}' -> submit pending", mutated=False)
        item = self._content_gen.generate_product(category, avoid_names=self._state.published_product_names)
        seller_token = self._sessions.acquire_seller_token(item.shop_id)
        short_id = uuid4().hex[:8]
        created = self._gateway.create_seller_product(
            seller_token,
            {
                "shop_id": item.shop_id,
                "category_id": item.category_id,
                "brand_id": item.brand_id,
                "name": item.name,
                "slug": f"{item.slug_base}-{short_id}",
                "description": item.description,
            },
        )
        pid = str(created["id"])
        sku_prefix = f"NAOH-LIVE-{short_id.upper()}"
        v1 = self._gateway.add_variant(
            seller_token,
            pid,
            {
                "sku": f"{sku_prefix}-1",
                "price": str(item.price),
                "attributes": item.attr_v1,
                "stock": self._policies.initial_variant_1_stock,
            },
        )
        self._gateway.add_variant(
            seller_token,
            pid,
            {
                "sku": f"{sku_prefix}-2",
                "price": str(item.price_v2),
                "attributes": item.attr_v2,
                "stock": self._policies.initial_variant_2_stock,
            },
        )
        self._gateway.add_image(seller_token, pid, item.image_url, variant_id=str(v1["id"]))
        self._gateway.submit_product(seller_token, pid)
        self._state.published_product_names.append(item.name)
        return EventResult(self.name, f"submitted product (pending): {item.name[:50]}")


class RestockLowInventoryUseCase:
    name = "restock_low_inventory"

    def __init__(
        self,
        gateway: MarketplaceGateway,
        sessions: SessionManager,
        policies: BehaviorPolicies,
        rng: random.Random,
    ) -> None:
        self._gateway = gateway
        self._sessions = sessions
        self._policies = policies
        self._rng = rng

    def execute(self, *, dry_run: bool = False) -> EventResult:
        shop_id = self._rng.choice(list(SHOP_DIRECTORY.keys()))
        if dry_run:
            return EventResult(self.name, f"[dry-run] check & restock shop={shop_id[-4:]}", mutated=False)
        seller_token = self._sessions.acquire_seller_token(shop_id)
        low_items = self._gateway.list_low_stock(seller_token, shop_id)
        if not low_items:
            return EventResult(self.name, f"shop={shop_id[-4:]} stock healthy", mutated=False)
        target = low_items[0]
        delta = self._policies.restock_delta
        self._gateway.adjust_stock(seller_token, str(target["variant_id"]), delta=delta, reason="Nhập bổ sung tồn kho định kỳ")
        return EventResult(self.name, f"restocked +{delta} units for SKU {target['sku']}")


class SubmitSellerApplicationUseCase:
    name = "seller_application"

    def __init__(
        self,
        gateway: MarketplaceGateway,
        content_gen: ContentGenerator,
        sessions: SessionManager,
        state: SimulationState,
        rng: random.Random,
    ) -> None:
        self._gateway = gateway
        self._content_gen = content_gen
        self._sessions = sessions
        self._state = state
        self._rng = rng

    def execute(self, *, dry_run: bool = False) -> EventResult:
        if dry_run:
            return EventResult(self.name, "[dry-run] LLM shop name -> submit application pending", mutated=False)
        customer = self._sessions.acquire_customer()
        if customer.account.email in self._state.seller_applied_emails:
            return EventResult(self.name, f"skipped: {customer.account.email} already applied", mutated=False)
        application = self._content_gen.generate_shop_application(self._rng.randint(100, 999))
        self._gateway.apply_seller(customer.token, application)
        self._state.seller_applied_emails.add(customer.account.email)
        return EventResult(self.name, f"submitted seller application (pending): {application.shop_name}")
