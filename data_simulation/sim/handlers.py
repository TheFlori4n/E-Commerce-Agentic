"""Simulation context and event handler registry (LLM-powered data -> backend API)."""

from __future__ import annotations

import random
from collections.abc import Callable

from sim.client import BackendApiClient
from sim.config import SimulationConfig
from sim.generators import CATEGORY_META, SHOP_NAMES, pick_cohort_category
from sim.handlers_customer import (
    handle_browse_and_engage,
    handle_place_and_progress_order,
    handle_post_review,
    handle_register_customer,
    handle_shop_message,
)
from sim.handlers_seller import (
    handle_publish_product,
    handle_restock_low_inventory,
    handle_seller_application,
)
from sim.llm_generator import LLMDataGenerator
from sim.state import SimCustomer, SimState

ROOT_CATEGORY_IDS: dict[int, str] = {n: meta[0] for n, meta in CATEGORY_META.items()}
SEEDED_SHOP_SELLER_EMAILS: dict[str, str] = {
    f"00000003-0000-0000-0004-0000000000{n:02d}": f"mock.seller{n}@naoh.com" for n in range(1, 11)
}


class SimContext:
    def __init__(
        self,
        config: SimulationConfig,
        client: BackendApiClient,
        llm: LLMDataGenerator,
        state: SimState,
        rng: random.Random,
    ) -> None:
        self.config = config
        self.client = client
        self.llm = llm
        self.state = state
        self.rng = rng
        self.shop_seller_emails = SEEDED_SHOP_SELLER_EMAILS
        self.shop_names = SHOP_NAMES

    def ensure_seller_token(self, shop_id: str | None = None) -> str:
        email = self.shop_seller_emails.get(shop_id or "", self.config.seller_email)
        token = self.state.seller_tokens.get(email)
        if not token:
            token = self.client.login(email, self.config.seller_password)
            self.state.seller_tokens[email] = token
        return token

    def ensure_customer(self) -> SimCustomer:
        if not self.state.customers:
            handle_register_customer(self)
        customer = self.rng.choice(self.state.customers)
        if not customer.access_token:
            customer.access_token = self.client.login(customer.email, customer.password)
        if not customer.address_id:
            addrs = self.client.list_addresses(customer.access_token)
            if addrs:
                customer.address_id = str(addrs[0]["id"])
            else:
                _, addr_payload = self.llm.generate_customer_profile()
                addr_payload["recipient_name"] = customer.full_name
                created = self.client.create_address(customer.access_token, addr_payload)
                customer.address_id = str(created["id"])
        return customer

    def pick_product_for_cohort(self, cohort_num: int) -> dict | None:
        cat_num = pick_cohort_category(self.rng, cohort_num)
        page = self.client.list_products(category_id=ROOT_CATEGORY_IDS[cat_num], page=1, page_size=20)
        items = page.get("items") or []
        if not items:
            items = (self.client.list_products(page=1, page_size=20)).get("items") or []
        return self.rng.choice(items) if items else None


EVENT_HANDLERS: dict[str, Callable[[SimContext], str]] = {
    "register_customer": handle_register_customer,
    "browse_and_engage": handle_browse_and_engage,
    "place_and_progress_order": handle_place_and_progress_order,
    "post_review": handle_post_review,
    "shop_message": handle_shop_message,
    "publish_product": handle_publish_product,
    "restock_low_inventory": handle_restock_low_inventory,
    "seller_application": handle_seller_application,
}
