"""In-memory test doubles implementing application ports for pure unit testing."""

from __future__ import annotations

from typing import Any

from app.domain.models import (
    AddressData,
    CustomerProfile,
    GeneratedProduct,
    ShopApplicationData,
    ShopChatTurn,
    SimulationState,
)
from app.domain.taxonomy import CategorySpec


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def register(self, email: str, full_name: str, password: str) -> dict[str, Any]:
        self.calls.append(f"register:{email}")
        return {"email": email, "full_name": full_name}

    def login(self, email: str, password: str) -> str:
        self.calls.append(f"login:{email}")
        return f"jwt-{email}"

    def create_address(self, token: str, address: AddressData) -> dict[str, Any]:
        self.calls.append("create_address")
        return {"id": "addr-1"}

    def list_addresses(self, token: str) -> list[dict[str, Any]]:
        self.calls.append("list_addresses")
        return [{"id": "addr-1"}]

    def add_wishlist(self, token: str, product_id: str) -> None:
        self.calls.append(f"add_wishlist:{product_id}")

    def follow_shop(self, token: str, shop_id: str) -> None:
        self.calls.append(f"follow_shop:{shop_id}")

    def list_products(self, *, category_id: str | None = None, page: int = 1, page_size: int = 20) -> dict[str, Any]:
        self.calls.append("list_products")
        return {
            "items": [
                {
                    "id": "prod-11112222",
                    "name": "Tai Nghe Bluetooth Sony WH-CH720N Chính Hãng",
                    "shop_id": "00000003-0000-0000-0004-000000000005",
                    "selected_variant": {"id": "var-1", "available_quantity": 10},
                }
            ]
        }

    def get_product(self, product_id: str) -> dict[str, Any]:
        self.calls.append(f"get_product:{product_id}")
        return {"id": product_id}

    def add_cart_item(self, token: str, variant_id: str, quantity: int = 1) -> dict[str, Any]:
        self.calls.append(f"add_cart:{variant_id}")
        return {"id": "cart-1"}

    def direct_checkout_quote(self, token: str, address_id: str, variant_id: str, quantity: int = 1) -> dict[str, Any]:
        self.calls.append("quote")
        return {"total_amount": "1590000.00", "quote_token": "qt-1"}

    def direct_checkout(self, token: str, address_id: str, variant_id: str, quantity: int, quote: dict[str, Any]) -> dict[str, Any]:
        self.calls.append("checkout")
        return {"id": "ord-1", "order_number": "ORD-001"}

    def get_order_detail(self, token: str, order_id: str) -> dict[str, Any]:
        self.calls.append("order_detail")
        return {
            "order": {"id": order_id, "order_number": "ORD-001", "status": "PENDING"},
            "shop_orders": [{"order": {"id": "part-1", "status": "PENDING"}, "shop_name": "CyberStore", "items": []}],
            "shipping_address": {},
        }

    def advance_shop_order(self, seller_token: str, part_id: str) -> dict[str, Any]:
        self.calls.append(f"advance:{part_id}")
        return {"status": "SHIPPED"}

    def cancel_shop_order_as_customer(self, token: str, part_id: str) -> dict[str, Any]:
        self.calls.append(f"cancel:{part_id}")
        return {"status": "CANCELLED"}

    def mark_shop_order_received(self, token: str, part_id: str) -> dict[str, Any]:
        self.calls.append(f"received:{part_id}")
        return {"status": "DELIVERED"}

    def list_review_candidates(self, token: str, page_size: int = 10) -> dict[str, Any]:
        self.calls.append("review_candidates")
        return {"items": [{"id": "item-1", "product_name": "Chuột Không Dây Logitech MX Anywhere 3S"}]}

    def create_review(self, token: str, order_item_id: str, rating: int, comment: str) -> dict[str, Any]:
        self.calls.append(f"review:{order_item_id}:{rating}")
        return {"id": "rev-1"}

    def open_shop_conversation(self, token: str, shop_id: str) -> dict[str, Any]:
        self.calls.append(f"open_conv:{shop_id}")
        return {"id": "conv-1"}

    def send_shop_message(self, token: str, conversation_id: str, body: str) -> dict[str, Any]:
        self.calls.append(f"send_msg:{conversation_id}")
        return {"id": "msg-1"}

    def create_seller_product(self, seller_token: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.calls.append("create_product")
        return {"id": "new-prod-1"}

    def add_variant(self, seller_token: str, product_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.calls.append("add_variant")
        return {"id": f"new-var-{len(self.calls)}"}

    def add_image(self, seller_token: str, product_id: str, url: str, variant_id: str | None = None) -> dict[str, Any]:
        self.calls.append("add_image")
        return {"id": "img-1"}

    def submit_product(self, seller_token: str, product_id: str) -> dict[str, Any]:
        self.calls.append("submit_product")
        return {"status": "pending"}

    def list_low_stock(self, seller_token: str, shop_id: str) -> list[dict[str, Any]]:
        self.calls.append("list_low_stock")
        return [{"variant_id": "v-low", "sku": "SKU-LOW-1"}]

    def adjust_stock(self, seller_token: str, variant_id: str, delta: int, reason: str) -> dict[str, Any]:
        self.calls.append(f"adjust_stock:{variant_id}:{delta}")
        return {"stock": 50}

    def apply_seller(self, token: str, application: ShopApplicationData) -> dict[str, Any]:
        self.calls.append(f"apply_seller:{application.slug}")
        return {"status": "pending"}


class FakeContentGenerator:
    def __init__(self) -> None:
        self.calls = 0

    def generate_product(self, category: CategorySpec, *, avoid_names: list[str] | None = None) -> GeneratedProduct:
        self.calls += 1
        return GeneratedProduct(
            category_num=category.num,
            category_id=category.category_id,
            shop_id=category.default_shop_id,
            brand_id=None,
            name="Bàn Phím Cơ Không Dây Keychron K2 Pro Bluetooth",
            slug_base="ban-phim-co-khong-day-keychron-k2-pro",
            description="Bàn phím cơ nhỏ gọn kết nối Bluetooth 5.1 ổn định, hỗ trợ hot-swap, bảo hành 12 tháng chính hãng.",
            price=2190000,
            price_v2=2390000,
            attr_v1={"mau_sac": "Đen", "switch": "Brown"},
            attr_v2={"mau_sac": "Trắng", "switch": "Red"},
            image_url=category.image_url,
        )

    def generate_customer_profile(self) -> CustomerProfile:
        self.calls += 1
        return CustomerProfile(
            full_name="Nguyễn Minh Quân",
            address=AddressData("Nguyễn Minh Quân", "0901234567", "TP. Hồ Chí Minh", "Quận 1", "Phường Bến Nghé", "15 Lê Lợi"),
        )

    def generate_review(self, product_name: str, rating: int) -> str:
        self.calls += 1
        return "Giao hàng nhanh, đóng gói chắc chắn, sản phẩm đúng mô tả và hoạt động mượt."

    def generate_shop_chat(self, shop_name: str, product_name: str | None = None) -> ShopChatTurn:
        self.calls += 1
        return ShopChatTurn("Shop ơi sản phẩm này còn bảo hành chính hãng không ạ?", "Dạ còn bảo hành 12 tháng chính hãng ạ!")

    def generate_shop_application(self, suffix: int) -> ShopApplicationData:
        self.calls += 1
        return ShopApplicationData("Gia Dụng Minh Anh Official", f"gia-dung-minh-anh-{suffix}", "individual")


class InMemoryStateRepository:
    def __init__(self, initial: SimulationState | None = None) -> None:
        self.state = initial or SimulationState()
        self.save_count = 0

    def load(self) -> SimulationState:
        return self.state

    def save(self, state: SimulationState) -> None:
        self.state = state
        self.save_count += 1
