"""Pure domain models and value objects (zero I/O or transport dependencies)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AddressData:
    recipient_name: str
    recipient_phone: str
    province: str
    district: str
    ward: str
    address_line: str
    is_default: bool = True

    def to_payload(self) -> dict[str, object]:
        return {
            "recipient_name": self.recipient_name,
            "recipient_phone": self.recipient_phone,
            "province": self.province,
            "district": self.district,
            "ward": self.ward,
            "address_line": self.address_line,
            "is_default": self.is_default,
        }


@dataclass(frozen=True)
class CustomerProfile:
    full_name: str
    address: AddressData


@dataclass(frozen=True)
class CustomerAccount:
    email: str
    full_name: str
    password: str
    cohort_category_num: int
    address_id: str | None = None

    def with_address(self, address_id: str) -> CustomerAccount:
        return CustomerAccount(
            email=self.email,
            full_name=self.full_name,
            password=self.password,
            cohort_category_num=self.cohort_category_num,
            address_id=address_id,
        )


@dataclass(frozen=True)
class GeneratedProduct:
    category_num: int
    category_id: str
    shop_id: str
    brand_id: str | None
    name: str
    slug_base: str
    description: str
    price: int
    price_v2: int
    attr_v1: dict[str, str]
    attr_v2: dict[str, str]
    image_url: str


@dataclass(frozen=True)
class ShopChatTurn:
    customer_message: str
    seller_reply: str


@dataclass(frozen=True)
class ShopApplicationData:
    shop_name: str
    slug: str
    business_type: str


@dataclass(frozen=True)
class EventResult:
    event_name: str
    summary: str
    mutated: bool = True


@dataclass
class SimulationState:
    """Pure persistent state aggregate (serialization lives in infrastructure)."""

    customers: list[CustomerAccount] = field(default_factory=list)
    published_product_names: list[str] = field(default_factory=list)
    seller_applied_emails: set[str] = field(default_factory=set)
    event_counts: dict[str, int] = field(default_factory=dict)

    def record_event(self, event_name: str) -> None:
        self.event_counts[event_name] = self.event_counts.get(event_name, 0) + 1

    def replace_customer(self, updated: CustomerAccount) -> None:
        self.customers = [updated if c.email == updated.email else c for c in self.customers]

    def summary_dict(self) -> dict[str, object]:
        return {
            "total_simulated_customers": len(self.customers),
            "published_llm_products": len(self.published_product_names),
            "event_counts": dict(self.event_counts),
        }
