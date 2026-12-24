"""Customer-side simulation use cases (strictly dependent on domain & application ports)."""

from __future__ import annotations

import random

from app.application.ports import ContentGenerator, MarketplaceGateway
from app.application.session_manager import SessionManager
from app.core.config import BehaviorPolicies
from app.domain.models import EventResult
from app.domain.taxonomy import SHOP_DIRECTORY


class RegisterCustomerUseCase:
    name = "register_customer"

    def __init__(self, sessions: SessionManager) -> None:
        self._sessions = sessions

    def execute(self, *, dry_run: bool = False) -> EventResult:
        if dry_run:
            return EventResult(self.name, "[dry-run] LLM profile -> register & add default address", mutated=False)
        customer = self._sessions.register_new_customer()
        return EventResult(self.name, f"registered {customer.account.email} ({customer.account.full_name})")


class BrowseAndEngageUseCase:
    name = "browse_and_engage"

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
        if dry_run:
            return EventResult(self.name, "[dry-run] search -> view -> wishlist/follow/cart", mutated=False)
        customer = self._sessions.acquire_customer()
        product = self._sessions.pick_product_for_cohort(customer.account.cohort_category_num)
        if not product:
            return EventResult(self.name, "skipped: no approved products available", mutated=False)
        pid, shop_id = str(product["id"]), str(product["shop_id"])
        self._gateway.get_product(pid)
        actions = ["viewed"]
        if self._rng.random() < self._policies.wishlist_probability:
            self._gateway.add_wishlist(customer.token, pid)
            actions.append("wishlisted")
        if self._rng.random() < self._policies.follow_shop_probability:
            self._gateway.follow_shop(customer.token, shop_id)
            actions.append("followed_shop")
        variant = product.get("selected_variant") or {}
        if (
            self._rng.random() < self._policies.add_to_cart_probability
            and variant.get("id")
            and int(variant.get("available_quantity", 0)) > 0
        ):
            self._gateway.add_cart_item(customer.token, str(variant["id"]), quantity=1)
            actions.append("added_to_cart")
        return EventResult(self.name, f"{customer.account.email} {'/'.join(actions)} product={pid[:8]}")


class PlaceAndProgressOrderUseCase:
    name = "place_and_progress_order"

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
        if dry_run:
            return EventResult(self.name, "[dry-run] quote -> direct checkout -> fulfill/cancel", mutated=False)
        customer = self._sessions.acquire_customer()
        product = self._sessions.pick_product_for_cohort(customer.account.cohort_category_num)
        if not product:
            return EventResult(self.name, "skipped: no approved products available", mutated=False)
        variant = product.get("selected_variant") or {}
        variant_id = str(variant.get("id", ""))
        if not variant_id or int(variant.get("available_quantity", 0)) < 1:
            return EventResult(self.name, "skipped: selected variant out of stock", mutated=False)
        quote = self._gateway.direct_checkout_quote(customer.token, customer.address_id, variant_id, 1)
        order = self._gateway.direct_checkout(customer.token, customer.address_id, variant_id, 1, quote)
        detail = self._gateway.get_order_detail(customer.token, str(order["id"]))
        shop_orders = detail.get("shop_orders") or []
        if not shop_orders:
            return EventResult(self.name, f"order {order['order_number']} created")
        first_part = shop_orders[0]
        part_order = first_part.get("order") if isinstance(first_part, dict) else None
        part_id = str(part_order["id"] if isinstance(part_order, dict) and "id" in part_order else first_part["id"])
        return self._progress_order(customer.token, str(product["shop_id"]), part_id, str(order["order_number"]))

    def _progress_order(self, customer_token: str, shop_id: str, part_id: str, order_number: str) -> EventResult:
        roll = self._rng.random()
        if roll < self._policies.order_cancel_probability:
            self._gateway.cancel_shop_order_as_customer(customer_token, part_id)
            return EventResult(self.name, f"order {order_number} CANCELLED")
        if roll < (self._policies.order_cancel_probability + self._policies.order_keep_pending_probability):
            return EventResult(self.name, f"order {order_number} left PENDING")
        seller_token = self._sessions.acquire_seller_token(shop_id)
        for _ in range(self._policies.seller_fulfillment_steps):
            self._gateway.advance_shop_order(seller_token, part_id)
        self._gateway.mark_shop_order_received(customer_token, part_id)
        return EventResult(self.name, f"order {order_number} completed (DELIVERED)")


class PostReviewUseCase:
    name = "post_review"

    def __init__(
        self,
        gateway: MarketplaceGateway,
        content_gen: ContentGenerator,
        sessions: SessionManager,
        policies: BehaviorPolicies,
        rng: random.Random,
    ) -> None:
        self._gateway = gateway
        self._content_gen = content_gen
        self._sessions = sessions
        self._policies = policies
        self._rng = rng

    def execute(self, *, dry_run: bool = False) -> EventResult:
        if dry_run:
            return EventResult(self.name, "[dry-run] LLM review -> POST /reviews", mutated=False)
        customer = self._sessions.acquire_customer()
        candidates = (self._gateway.list_review_candidates(customer.token)).get("items") or []
        if not candidates:
            return EventResult(self.name, f"skipped: no delivered candidates for {customer.account.email}", mutated=False)
        target = self._rng.choice(candidates)
        rating = self._rng.choices((5, 4, 3), weights=self._policies.review_rating_weights, k=1)[0]
        comment = self._content_gen.generate_review(str(target["product_name"]), rating)
        self._gateway.create_review(customer.token, str(target["id"]), rating, comment)
        return EventResult(self.name, f"{customer.account.email} posted {rating}* review on {target['product_name'][:40]}")


class ShopMessageUseCase:
    name = "shop_message"

    def __init__(
        self,
        gateway: MarketplaceGateway,
        content_gen: ContentGenerator,
        sessions: SessionManager,
        policies: BehaviorPolicies,
        rng: random.Random,
    ) -> None:
        self._gateway = gateway
        self._content_gen = content_gen
        self._sessions = sessions
        self._policies = policies
        self._rng = rng

    def execute(self, *, dry_run: bool = False) -> EventResult:
        if dry_run:
            return EventResult(self.name, "[dry-run] LLM Q&A -> shop conversation", mutated=False)
        customer = self._sessions.acquire_customer()
        shop_id = self._rng.choice(list(SHOP_DIRECTORY.keys()))
        shop_name = SHOP_DIRECTORY[shop_id][0]
        product = self._sessions.pick_product_for_cohort(customer.account.cohort_category_num)
        chat = self._content_gen.generate_shop_chat(shop_name, str(product["name"]) if product else None)
        conv_id = str(self._gateway.open_shop_conversation(customer.token, shop_id)["id"])
        self._gateway.send_shop_message(customer.token, conv_id, chat.customer_message)
        if self._rng.random() < self._policies.seller_reply_probability:
            self._gateway.send_shop_message(self._sessions.acquire_seller_token(shop_id), conv_id, chat.seller_reply)
        return EventResult(self.name, f"{customer.account.email} messaged {shop_name}")
