"""HTTP adapter implementing MarketplaceGateway against ecom-backend REST APIs."""

from __future__ import annotations

from typing import Any, Self
from uuid import uuid4

import httpx

from app.domain.errors import GatewayError
from app.domain.models import AddressData, ShopApplicationData


class HttpxMarketplaceGateway:
    """Calls customer and seller endpoints on ecom-backend (never admin or agent)."""

    def __init__(self, base_url: str, *, timeout: float = 15.0, client: httpx.Client | None = None) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _req(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            resp = self._client.request(method, path, headers=headers, json=json_body, params=params)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise GatewayError(f"Backend {method} {path} failed: {exc}") from exc
        return None if resp.status_code == 204 or not resp.content else resp.json()

    def register(self, email: str, full_name: str, password: str) -> dict[str, Any]:
        return self._req("POST", "/auth/register", json_body={"email": email, "full_name": full_name, "password": password, "confirm_password": password})

    def login(self, email: str, password: str) -> str:
        return str(self._req("POST", "/auth/login", json_body={"email": email, "password": password})["access_token"])

    def create_address(self, token: str, address: AddressData) -> dict[str, Any]:
        return self._req("POST", "/users/me/addresses", token=token, json_body=address.to_payload())

    def list_addresses(self, token: str) -> list[dict[str, Any]]:
        return list(self._req("GET", "/users/me/addresses", token=token) or [])

    def add_wishlist(self, token: str, product_id: str) -> None:
        self._req("POST", f"/users/me/wishlists/{product_id}", token=token)

    def follow_shop(self, token: str, shop_id: str) -> None:
        self._req("POST", f"/users/me/followed-shops/{shop_id}", token=token)

    def list_products(self, *, category_id: str | None = None, page: int = 1, page_size: int = 20) -> dict[str, Any]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if category_id:
            params["category_id"] = category_id
        return self._req("GET", "/products", params=params)

    def get_product(self, product_id: str) -> dict[str, Any]:
        return self._req("GET", f"/products/{product_id}")

    def add_cart_item(self, token: str, variant_id: str, quantity: int = 1) -> dict[str, Any]:
        return self._req("POST", "/cart/items", token=token, json_body={"variant_id": variant_id, "quantity": quantity})

    def direct_checkout_quote(self, token: str, address_id: str, variant_id: str, quantity: int = 1) -> dict[str, Any]:
        return self._req("POST", "/checkout/direct/quote", token=token, json_body={"address_id": address_id, "payment_method": "COD", "variant_id": variant_id, "quantity": quantity})

    def direct_checkout(self, token: str, address_id: str, variant_id: str, quantity: int, quote: dict[str, Any]) -> dict[str, Any]:
        return self._req(
            "POST",
            "/checkout/direct",
            token=token,
            json_body={
                "address_id": address_id,
                "payment_method": "COD",
                "variant_id": variant_id,
                "quantity": quantity,
                "expected_total": quote["total_amount"],
                "quote_token": quote["quote_token"],
                "idempotency_key": str(uuid4()),
            },
        )

    def get_order_detail(self, token: str, order_id: str) -> dict[str, Any]:
        return self._req("GET", f"/orders/{order_id}", token=token)

    def advance_shop_order(self, seller_token: str, part_id: str) -> dict[str, Any]:
        return self._req("POST", f"/seller/shop-orders/{part_id}/advance", token=seller_token)

    def cancel_shop_order_as_customer(self, token: str, part_id: str) -> dict[str, Any]:
        return self._req("POST", f"/orders/shop-orders/{part_id}/cancel", token=token)

    def mark_shop_order_received(self, token: str, part_id: str) -> dict[str, Any]:
        return self._req("POST", f"/orders/shop-orders/{part_id}/received", token=token)

    def list_review_candidates(self, token: str, page_size: int = 10) -> dict[str, Any]:
        return self._req("GET", "/reviews/candidates", token=token, params={"page": 1, "page_size": page_size})

    def create_review(self, token: str, order_item_id: str, rating: int, comment: str) -> dict[str, Any]:
        return self._req("POST", "/reviews", token=token, json_body={"order_item_id": order_item_id, "rating": rating, "comment": comment})

    def open_shop_conversation(self, token: str, shop_id: str) -> dict[str, Any]:
        return self._req("POST", f"/shops/{shop_id}/messages/conversations", token=token)

    def send_shop_message(self, token: str, conversation_id: str, body: str) -> dict[str, Any]:
        return self._req("POST", f"/messages/conversations/{conversation_id}/messages", token=token, json_body={"body": body})

    def create_seller_product(self, seller_token: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._req("POST", "/seller/products", token=seller_token, json_body=payload)

    def add_variant(self, seller_token: str, product_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._req("POST", f"/seller/products/{product_id}/variants", token=seller_token, json_body=payload)

    def add_image(self, seller_token: str, product_id: str, url: str, variant_id: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"url": url, "sort_order": 0}
        if variant_id:
            body["variant_id"] = variant_id
        return self._req("POST", f"/seller/products/{product_id}/images", token=seller_token, json_body=body)

    def submit_product(self, seller_token: str, product_id: str) -> dict[str, Any]:
        return self._req("POST", f"/seller/products/{product_id}/submit", token=seller_token)

    def list_low_stock(self, seller_token: str, shop_id: str) -> list[dict[str, Any]]:
        return list(self._req("GET", f"/seller/inventory/shops/{shop_id}/low-stock", token=seller_token) or [])

    def adjust_stock(self, seller_token: str, variant_id: str, delta: int, reason: str) -> dict[str, Any]:
        return self._req("POST", f"/seller/inventory/{variant_id}/adjust", token=seller_token, json_body={"delta": delta, "reason": reason})

    def apply_seller(self, token: str, application: ShopApplicationData) -> dict[str, Any]:
        return self._req(
            "POST",
            "/seller-applications",
            token=token,
            json_body={
                "shop_name": application.shop_name,
                "slug": application.slug,
                "business_type": application.business_type,
            },
        )
