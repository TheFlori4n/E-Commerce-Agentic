"""Session manager isolating ephemeral auth tokens and cohort product lookup."""

from __future__ import annotations

import random
from dataclasses import dataclass

from app.application.ports import ContentGenerator, MarketplaceGateway
from app.core.config import SimulationConfig
from app.domain.models import AddressData, CustomerAccount, SimulationState
from app.domain.taxonomy import CATEGORIES, SHOP_DIRECTORY, pick_cohort_category


@dataclass(frozen=True)
class AuthenticatedCustomer:
    account: CustomerAccount
    token: str
    address_id: str


class SessionManager:
    """Manages runtime JWT tokens without polluting persistent domain state."""

    def __init__(
        self,
        config: SimulationConfig,
        gateway: MarketplaceGateway,
        content_gen: ContentGenerator,
        state: SimulationState,
        rng: random.Random,
    ) -> None:
        self._config = config
        self._gateway = gateway
        self._content_gen = content_gen
        self._state = state
        self._rng = rng
        self._customer_tokens: dict[str, str] = {}
        self._seller_tokens: dict[str, str] = {}

    def register_new_customer(self) -> AuthenticatedCustomer:
        idx = len(self._state.customers) + 1
        suffix = self._rng.randint(1000, 9999)
        email = f"khachhang.{idx}.{suffix}@naoh-sim.vn"
        cohort = self._rng.randint(1, len(CATEGORIES))
        profile = self._content_gen.generate_customer_profile()
        self._gateway.register(email, profile.full_name, self._config.customer_password)
        token = self._gateway.login(email, self._config.customer_password)
        created_addr = self._gateway.create_address(token, profile.address)
        address_id = str(created_addr["id"])
        account = CustomerAccount(
            email=email,
            full_name=profile.full_name,
            password=self._config.customer_password,
            cohort_category_num=cohort,
            address_id=address_id,
        )
        self._state.customers.append(account)
        self._customer_tokens[email] = token
        return AuthenticatedCustomer(account=account, token=token, address_id=address_id)

    def acquire_customer(self) -> AuthenticatedCustomer:
        if not self._state.customers:
            return self.register_new_customer()
        account = self._rng.choice(self._state.customers)
        token = self._customer_tokens.get(account.email)
        if not token:
            token = self._gateway.login(account.email, account.password)
            self._customer_tokens[account.email] = token
        address_id = account.address_id
        if not address_id:
            address_id = self._ensure_customer_address(account, token)
            account = account.with_address(address_id)
            self._state.replace_customer(account)
        return AuthenticatedCustomer(account=account, token=token, address_id=address_id)

    def _ensure_customer_address(self, account: CustomerAccount, token: str) -> str:
        existing = self._gateway.list_addresses(token)
        if existing:
            return str(existing[0]["id"])
        profile = self._content_gen.generate_customer_profile()
        aligned = AddressData(
            recipient_name=account.full_name,
            recipient_phone=profile.address.recipient_phone,
            province=profile.address.province,
            district=profile.address.district,
            ward=profile.address.ward,
            address_line=profile.address.address_line,
            is_default=True,
        )
        return str(self._gateway.create_address(token, aligned)["id"])

    def acquire_seller_token(self, shop_id: str | None = None) -> str:
        shop_entry = SHOP_DIRECTORY.get(shop_id or "")
        email = shop_entry[1] if shop_entry else self._config.seller_email
        token = self._seller_tokens.get(email)
        if not token:
            token = self._gateway.login(email, self._config.seller_password)
            self._seller_tokens[email] = token
        return token

    def pick_product_for_cohort(self, cohort_num: int) -> dict | None:
        category = pick_cohort_category(self._rng, cohort_num)
        page = self._gateway.list_products(category_id=category.category_id, page=1, page_size=20)
        items = page.get("items") or []
        if not items:
            items = self._gateway.list_products(page=1, page_size=20).get("items") or []
        return self._rng.choice(items) if items else None
