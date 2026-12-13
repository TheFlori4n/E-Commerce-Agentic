"""Unit tests for the LLM-powered NAOH real-time e-commerce simulator."""

from __future__ import annotations

import json
import random
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from sim.client import BackendApiClient
from sim.config import SimulationConfig
from sim.generators import infer_brand_id, pick_cohort_category
from sim.handlers import EVENT_HANDLERS, SimContext
from sim.llm_generator import LLMDataGenerator
from sim.runner import SimulationRunner
from sim.state import SimState


def _make_llm_transport(recorded_llm: list[str]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        prompt = body["messages"][1]["content"]
        recorded_llm.append(prompt[:40])
        if "Tạo 1 sản phẩm" in prompt:
            payload = {
                "name": "Tai nghe Bluetooth Sony WH-ULT900N chống ồn tăng cường bass",
                "description": (
                    "Tai nghe chụp tai không dây Sony WH-ULT900N mang lại âm trầm bùng nổ với nút bấm ULT chuyên biệt. "
                    "Điểm nổi bật: Chống ồn chủ động chip V1, đệm tai mềm thoáng đeo lâu không mỏi, kết nối đa điểm 2 thiết bị. "
                    "Thông số: Driver 40mm, pin 30 giờ bật ANC, sạc nhanh USB-C. Bảo hành chính hãng 12 tháng toàn quốc."
                ),
                "price": 4290000,
                "price_v2": 4390000,
                "attr_v1": {"mau_sac": "Đen", "ket_noi": "Bluetooth 5.2"},
                "attr_v2": {"mau_sac": "Trắng Xám", "ket_noi": "Bluetooth 5.2"},
            }
            content = f"```json\n{json.dumps(payload, ensure_ascii=False)}\n```"
        elif "họ tên Việt Nam" in prompt:
            content = json.dumps({
                "full_name": "Nguyễn Thảo Vy",
                "phone": "0908123456",
                "province": "TP. Hồ Chí Minh",
                "district": "Quận 3",
                "ward": "Phường Võ Thị Sáu",
                "address_line": "Số 125 Đường Pasteur",
            }, ensure_ascii=False)
        elif "đánh giá ngắn" in prompt:
            content = json.dumps({"comment": "Sản phẩm chính hãng đúng thông số, đóng gói chắc chắn và giao nhanh."}, ensure_ascii=False)
        elif "lượt hỏi ngắn" in prompt:
            content = json.dumps({
                "customer_message": "Chào shop, sản phẩm này còn hàng và bảo hành bao lâu ạ?",
                "seller_reply": "Chào bạn! Sản phẩm sẵn kho và bảo hành chính hãng 12 tháng bạn nhé.",
            }, ensure_ascii=False)
        else:
            content = json.dumps({"shop_name": "Công Nghệ Xanh Sài Gòn", "business_type": "company"}, ensure_ascii=False)
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    return httpx.MockTransport(handler)


def _make_backend_transport(recorded: list[tuple[str, str]]) -> httpx.MockTransport:
    product_id, variant_id = str(uuid4()), str(uuid4())
    shop_id = "00000003-0000-0000-0004-000000000001"
    order_id, part_id, order_item_id = str(uuid4()), str(uuid4()), str(uuid4())

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/api/v1")
        recorded.append((request.method, path))
        if path == "/auth/register":
            return httpx.Response(201, json={"id": str(uuid4())})
        if path == "/auth/login":
            return httpx.Response(200, json={"access_token": "tok-sim-123"})
        if path == "/users/me/addresses":
            return httpx.Response(201 if request.method == "POST" else 200, json={"id": str(uuid4())} if request.method == "POST" else [{"id": str(uuid4())}])
        if path.startswith(("/users/me/wishlists/", "/users/me/followed-shops/")):
            return httpx.Response(204)
        if path == "/products":
            return httpx.Response(200, json={"items": [{"id": product_id, "shop_id": shop_id, "name": "Samsung Galaxy S24", "selected_variant": {"id": variant_id, "available_quantity": 20}}]})
        if path == f"/products/{product_id}":
            return httpx.Response(200, json={"id": product_id, "shop_id": shop_id})
        if path == "/cart/items":
            return httpx.Response(201, json={"id": str(uuid4())})
        if path == "/checkout/direct/quote":
            return httpx.Response(200, json={"total_amount": "1500000.00", "quote_token": "a" * 64})
        if path == "/checkout/direct":
            return httpx.Response(201, json={"id": order_id, "order_number": "NAOH-SIM-001", "status": "PENDING"})
        if path == f"/orders/{order_id}":
            return httpx.Response(200, json={"id": order_id, "shop_orders": [{"id": part_id, "status": "PENDING"}]})
        if path.endswith(("/advance", "/cancel", "/received")):
            return httpx.Response(200, json={"id": part_id, "status": "DELIVERED"})
        if path == "/reviews/candidates":
            return httpx.Response(200, json={"items": [{"id": order_item_id, "product_name": "Samsung Galaxy S24"}]})
        if path in ("/reviews", "/seller-applications") or path.endswith(("/messages", "/variants", "/images")):
            return httpx.Response(201, json={"id": variant_id})
        if path.endswith("/messages/conversations"):
            return httpx.Response(200, json={"id": str(uuid4())})
        if path == "/seller/products":
            return httpx.Response(201, json={"id": product_id, "status": "draft"})
        if path.endswith("/submit"):
            return httpx.Response(200, json={"id": product_id, "status": "pending"})
        if path.endswith("/low-stock"):
            return httpx.Response(200, json=[{"variant_id": variant_id, "sku": "NAOH-03-0001"}])
        if path.endswith("/adjust"):
            return httpx.Response(200, json={"variant_id": variant_id, "quantity_on_hand": 42})
        return httpx.Response(404, json={"detail": f"unhandled {request.method} {path}"})

    return httpx.MockTransport(handler)


@pytest.mark.unit
def test_dry_run_makes_zero_http_and_llm_calls(tmp_path: Path) -> None:
    recorded_api: list[tuple[str, str]] = []
    recorded_llm: list[str] = []
    client = BackendApiClient("http://test.local/api/v1", client=httpx.Client(base_url="http://test.local/api/v1", transport=_make_backend_transport(recorded_api)))
    llm = LLMDataGenerator("http://llm.local/v1", "", "test-model", client=httpx.Client(base_url="http://llm.local/v1", transport=_make_llm_transport(recorded_llm)))
    cfg = SimulationConfig(base_url="http://test.local/api/v1", mode="burst", max_events=10, dry_run=True, llm_api_key="", state_path=tmp_path / "state.json")
    summary = SimulationRunner(cfg, client=client, llm=llm, sleep_fn=lambda _: None).run()
    assert summary["executed_events"] == 10 and summary["errors"] == 0
    assert recorded_api == [] and recorded_llm == []


@pytest.mark.unit
def test_missing_llm_api_key_fails_fast_in_live_mode(tmp_path: Path) -> None:
    cfg = SimulationConfig(mode="burst", max_events=1, dry_run=False, llm_api_key="", state_path=tmp_path / "state.json")
    with pytest.raises(ValueError, match="SIM_LLM_API_KEY"):
        cfg.validate()


@pytest.mark.unit
def test_all_handlers_use_llm_and_call_backend_apis(tmp_path: Path) -> None:
    recorded_api: list[tuple[str, str]] = []
    recorded_llm: list[str] = []
    client = BackendApiClient("http://test.local/api/v1", client=httpx.Client(base_url="http://test.local/api/v1", transport=_make_backend_transport(recorded_api)))
    llm = LLMDataGenerator("http://llm.local/v1", "sk-test", "test-model", client=httpx.Client(base_url="http://llm.local/v1", transport=_make_llm_transport(recorded_llm)))
    cfg = SimulationConfig(base_url="http://test.local/api/v1", llm_api_key="sk-test", state_path=tmp_path / "state.json")
    state = SimState()
    ctx = SimContext(cfg, client, llm, state, random.Random(7))

    for name, fn in EVENT_HANDLERS.items():
        assert len(fn(ctx)) > 5, f"Handler {name} failed"

    assert len(recorded_llm) == 5  # register, review, chat, product, seller_application
    assert all("/assistant" not in path and "/chat" not in path and not path.startswith("/admin") for _, path in recorded_api)
    assert len(state.customers) == 1
    assert len(state.published_product_names) == 1
    assert infer_brand_id("Tai nghe Sony WH-ULT900N") is not None
    assert 1 <= pick_cohort_category(random.Random(1), 2) <= 10


@pytest.mark.unit
def test_realtime_runner_persists_llm_published_products(tmp_path: Path) -> None:
    recorded_api: list[tuple[str, str]] = []
    recorded_llm: list[str] = []
    sleeps: list[float] = []
    state_file = tmp_path / "sim_state.json"
    client = BackendApiClient("http://test.local/api/v1", client=httpx.Client(base_url="http://test.local/api/v1", transport=_make_backend_transport(recorded_api)))
    llm = LLMDataGenerator("http://llm.local/v1", "sk-test", "test-model", client=httpx.Client(base_url="http://llm.local/v1", transport=_make_llm_transport(recorded_llm)))
    cfg = SimulationConfig(
        base_url="http://test.local/api/v1",
        llm_api_key="sk-test",
        mode="realtime",
        interval_min_seconds=1.0,
        interval_max_seconds=2.0,
        max_events=8,
        seed=99,
        state_path=state_file,
    )
    summary = SimulationRunner(cfg, client=client, llm=llm, sleep_fn=sleeps.append).run()
    assert summary["executed_events"] == 8 and summary["errors"] == 0
    assert len(sleeps) == 7
    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert sum(saved["event_counts"].values()) == 8
