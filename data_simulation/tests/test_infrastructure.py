"""Infrastructure adapter contract tests using httpx.MockTransport and tmp_path."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from app.domain.errors import ContentValidationError, GatewayError, MissingConfigError
from app.domain.models import CustomerAccount, ShopApplicationData, SimulationState
from app.domain.taxonomy import CATEGORIES
from app.infrastructure.backend_gateway import HttpxMarketplaceGateway
from app.infrastructure.json_state_repository import JsonFileStateRepository
from app.infrastructure.llm_generator import OpenAICompatibleContentGenerator


@pytest.mark.unit
def test_backend_gateway_requests_headers_and_error_wrapping() -> None:
    seen: list[tuple[str, str, str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path, request.headers.get("authorization")))
        if request.url.path == "/api/v1/auth/login":
            return httpx.Response(200, json={"access_token": "tok-123"})
        if request.url.path == "/api/v1/users/me/wishlists/p1":
            return httpx.Response(204)
        if request.url.path == "/api/v1/seller-applications":
            body = json.loads(request.content.decode("utf-8"))
            assert body["shop_name"] == "Gia Dụng An Nhiên"
            return httpx.Response(201, json={"status": "pending"})
        if request.url.path == "/api/v1/seller/inventory/shops/shop-1/low-stock":
            return httpx.Response(200, json=[{"variant_id": "v-1", "sku": "SKU-1"}])
        if request.url.path == "/api/v1/seller/inventory/v-1/adjust":
            return httpx.Response(200, json={"variant_id": "v-1", "quantity_on_hand": 50})
        return httpx.Response(500, json={"detail": "boom"})

    client = httpx.Client(base_url="http://test.local/api/v1", transport=httpx.MockTransport(handler))
    with HttpxMarketplaceGateway("http://test.local/api/v1", client=client) as gw:
        token = gw.login("user@example.com", "Pass123!")
        assert token == "tok-123"
        gw.add_wishlist(token, "p1")
        resp = gw.apply_seller(token, ShopApplicationData("Gia Dụng An Nhiên", "gia-dung-an-nhien-1", "individual"))
        assert resp["status"] == "pending"
        assert gw.list_low_stock(token, "shop-1")[0]["variant_id"] == "v-1"
        assert gw.adjust_stock(token, "v-1", 40, "Nhập kho")["quantity_on_hand"] == 50
        with pytest.raises(GatewayError):
            gw.get_product("bad-id")

    assert ("POST", "/api/v1/users/me/wishlists/p1", "Bearer tok-123") in seen
    assert all("/admin" not in path and "/assistant" not in path for _, path, _ in seen)


@pytest.mark.unit
def test_llm_generator_parses_fenced_json_strips_html_and_clamps_price() -> None:
    payload = {
        "name": "<b>Điện Thoại Samsung Galaxy A55 5G 256GB</b>",
        "description": "<p>Màn hình Super AMOLED 120Hz sắc nét, pin 5000mAh dùng cả ngày, khung kim loại chắc chắn và bảo hành chính hãng 12 tháng toàn quốc.</p>",
        "price": 999999999,
        "price_v2": 100,
        "attr_v1": {"mau_sac": "Xanh Đen", "bo_nho": "128GB"},
        "attr_v2": "invalid-not-a-dict",
    }
    fenced = f"```json\n{json.dumps(payload, ensure_ascii=False)}\n```"

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": fenced}}]})

    client = httpx.Client(base_url="https://llm.local/v1", transport=httpx.MockTransport(handler))
    with OpenAICompatibleContentGenerator("https://llm.local/v1", "sk-test", "gpt-4o-mini", client=client) as gen:
        product = gen.generate_product(CATEGORIES[1])

    assert product.name == "Điện Thoại Samsung Galaxy A55 5G 256GB"
    assert "<p>" not in product.description
    assert product.brand_id == "00000003-0000-0000-0006-000000000002"
    assert product.price == CATEGORIES[1].max_price_vnd
    assert product.price_v2 == CATEGORIES[1].min_price_vnd
    assert product.attr_v2 == {"mau_sac": "Trắng", "phien_ban": "Nâng cấp"}


@pytest.mark.unit
def test_llm_generator_rejects_forbidden_words_missing_key_and_http_error() -> None:
    def bad_review_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps({"comment": "Đây là nhận xét demo giả lập thôi"})}}]})

    client_bad = httpx.Client(base_url="https://llm.local/v1", transport=httpx.MockTransport(bad_review_handler))
    with (
        OpenAICompatibleContentGenerator("https://llm.local/v1", "sk-test", "gpt-4o-mini", client=client_bad) as gen,
        pytest.raises(ContentValidationError),
    ):
        gen.generate_review("Áo Khoác Gió", 5)

    with (
        OpenAICompatibleContentGenerator("https://llm.local/v1", "", "gpt-4o-mini", client=client_bad) as no_key,
        pytest.raises(MissingConfigError),
    ):
        no_key.generate_customer_profile()

    client_err = httpx.Client(
        base_url="https://llm.local/v1",
        transport=httpx.MockTransport(lambda _req: httpx.Response(503, text="unavailable")),
    )
    with (
        OpenAICompatibleContentGenerator("https://llm.local/v1", "sk-test", "gpt-4o-mini", client=client_err) as err_gen,
        pytest.raises(GatewayError),
    ):
        err_gen.generate_shop_application(101)


@pytest.mark.unit
def test_llm_generator_handles_nested_aliased_profile_and_prose_wrapped_json() -> None:
    raw = (
        "Dưới đây là hồ sơ khách hàng:\n"
        '{"customer": {"name": "Lê Hoàng Nam", "phone_number": "0912-345-678"}, '
        '"address": {"city": "Đà Nẵng", "quan_huyen": "Quận Hải Châu", '
        '"phuong_xa": "Phường Thạch Thang", "dia_chi": "45 Lê Duẩn"}}'
    )
    client = httpx.Client(
        base_url="https://llm.local/v1",
        transport=httpx.MockTransport(lambda _req: httpx.Response(200, json={"choices": [{"message": {"content": raw}}]})),
    )
    with OpenAICompatibleContentGenerator("https://llm.local/v1", "sk-test", "cx/gpt-6-luna", client=client) as gen:
        profile = gen.generate_customer_profile()

    assert profile.full_name == "Lê Hoàng Nam"
    assert profile.address.recipient_phone == "0912345678"
    assert profile.address.province == "Đà Nẵng"
    assert profile.address.address_line == "45 Lê Duẩn"


@pytest.mark.unit
def test_json_state_repository_round_trip_and_corrupted_file_recovery(tmp_path: Path) -> None:
    state_file = tmp_path / "nested" / "sim_state.json"
    repo = JsonFileStateRepository(state_file)
    assert repo.load().customers == []

    original = SimulationState(
        customers=[CustomerAccount("khach@naoh-sim.vn", "Trần Thu Hà", "SimPass123!", 3, "addr-9")],
        published_product_names=["Loa Bluetooth JBL Flip 6"],
        seller_applied_emails={"khach@naoh-sim.vn"},
        event_counts={"register_customer": 1},
    )
    repo.save(original)

    raw_text = state_file.read_text(encoding="utf-8")
    assert "token" not in raw_text.lower()
    loaded = repo.load()
    assert loaded.customers == original.customers
    assert loaded.published_product_names == ["Loa Bluetooth JBL Flip 6"]
    assert loaded.seller_applied_emails == {"khach@naoh-sim.vn"}
    assert loaded.event_counts == {"register_customer": 1}

    state_file.write_text("{corrupt-json", encoding="utf-8")
    assert repo.load().customers == []
