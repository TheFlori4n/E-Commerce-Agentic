"""Unit tests covering Parts 1, 2, 3, and 4 agent improvements."""

from __future__ import annotations

import json
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from app.application.constraint_tracker import (
    apply_strict_price_bound,
    filter_matching_head_items,
    reconcile_search_constraints,
    update_constraints_from_user_message,
)
from app.application.evidence_distiller import EvidenceDistiller, split_locked_and_narrative
from app.application.response_verifier import reconcile_response_cards
from app.application.summarizer import ConversationSummarizer
from app.application.tool_guardrails import (
    build_agentic_followup_hint,
    build_zero_low_stock_note,
    build_zero_match_search_note,
    normalize_attribute_value,
)
from app.application.tool_registry import ToolContext
from app.domain.catalog import ProductCard, SearchProductsArgs, ShopCard
from app.domain.chat import ConversationState, StoredMessage, WorkingConstraints
from app.infrastructure.llm_gateway import LLMCompletion, LLMUsage
from app.infrastructure.telemetry import TurnTrace


def _product(name: str, price: str) -> ProductCard:
    return ProductCard(
        id=uuid4(),
        shop_id=uuid4(),
        shop_name="TechZone",
        name=name,
        slug=name.lower().replace(" ", "-"),
        category_id=uuid4(),
        min_price=Decimal(price),
        average_rating=4.8,
        review_count=12,
        sold_count=30,
        thumbnail_url=None,
        selected_variant={},
    )


def _shop(name: str) -> ShopCard:
    return ShopCard(
        id=uuid4(),
        name=name,
        slug=name.lower().replace(" ", "-"),
        status="active",
        is_on_vacation=False,
    )


class _StubDistillerLLM:
    def __init__(self, output_text: str | None = None, *, fail: bool = False) -> None:
        self.output_text = output_text or json.dumps(
            {
                "criteria_check": [
                    {"criterion": "họp online / micro", "status": "not_mentioned", "evidence": ""},
                    {"criterion": "pin lâu", "status": "supported", "evidence": "Pin 30 giờ"},
                ],
                "key_facts": ["Pin 30 giờ", "Chống ồn ANC"],
                "warnings": [],
            },
            ensure_ascii=False,
        )
        self.fail = fail
        self.calls = 0

    async def complete(self, **kwargs):
        self.calls += 1
        if self.fail:
            raise TimeoutError("distiller timeout")
        return LLMCompletion(
            output=[],
            output_text=self.output_text,
            usage=LLMUsage(input_tokens=320, output_tokens=80, cached_tokens=100),
        )


def test_part2_strict_lt_and_core_intent_preservation() -> None:
    state = ConversationState()
    state = update_constraints_from_user_message(
        "Tìm giày chạy bộ dưới 2 triệu", mode="customer", state=state
    )
    assert state.working_constraints.price_op == "lt"
    assert state.working_constraints.strict_max_price == Decimal(2000000)

    items = [_product("Giày A", "1950000"), _product("Giày B", "2000000")]
    bounded = apply_strict_price_bound(
        items,
        SearchProductsArgs(search="giày chạy bộ", max_price=Decimal(2000000)),
        state.working_constraints,
    )
    assert [p.name for p in bounded] == ["Giày A"]

    # Preserving core_intent="laptop" when clearing max_price
    laptop_state = ConversationState(
        filters=SearchProductsArgs(search="laptop", max_price=Decimal(20000000), sort="price_asc"),
        working_constraints=WorkingConstraints(core_intent="laptop", price_op="lt"),
    )
    updates, next_wc = reconcile_search_constraints(
        update_fields={},
        clear_filters=frozenset({"max_price"}),
        reset_all=False,
        state=laptop_state,
    )
    assert next_wc.core_intent == "laptop"
    assert next_wc.price_op == "lte"
    assert "search" not in updates or updates["search"] == "laptop"

    # Head-category filtering blocks accessories (including "Túi chống sốc laptop") on price_asc
    mixed = [
        _product("Túi chống sốc laptop 14 inch", "150000"),
        _product("Đế tản nhiệt laptop 2 quạt", "180000"),
        _product("Laptop ASUS Vivobook", "12500000"),
    ]
    assert [p.name for p in filter_matching_head_items(mixed, "laptop")] == ["Laptop ASUS Vivobook"]
    # strict_max_price_lt is enforced in code, NOT leaked into prompt_context
    assert "strict_max_price_lt" not in state.prompt_context().get("working_constraints", {})


def test_part2_seller_custom_threshold_extraction() -> None:
    state = update_constraints_from_user_message(
        "Ghi nhớ: tôi luôn muốn cảnh báo tồn kho theo ngưỡng dưới 10 sản phẩm.",
        mode="seller",
        state=ConversationState(),
    )
    assert state.working_constraints.custom_low_stock_threshold == 10
    assert state.prompt_context()["working_constraints"]["custom_low_stock_threshold"] == 10


def test_part3_response_filters_and_card_auto_repair() -> None:
    # Admin/Seller without search_products must return empty applied_filters
    clean_state = ConversationState()
    assert clean_state.response_filters(mode="admin", used_product_search=False) == {}
    assert clean_state.response_filters(mode="seller", used_product_search=False) == {}
    assert clean_state.response_filters(mode="customer", used_product_search=False) == {}

    # Customer search keeps only explicit/non-default filters
    searched_state = ConversationState(
        filters=SearchProductsArgs(search="điện thoại", brand="Samsung", page=1),
        has_active_search_filters=True,
        explicit_search_fields=["search", "brand", "page"],
    )
    rf = searched_state.response_filters(mode="customer", used_product_search=True)
    assert rf == {"search": "điện thoại", "brand": "Samsung", "page": 1}
    assert "sort" not in rf
    assert "page_size" not in rf

    # Missing shop_cards repaired when shop was returned and mentioned
    shop = _shop("Công Nghệ Số TechZone")
    ctx = ToolContext(catalog=None, state=clean_state, shops={shop.id: shop})
    _, shops = reconcile_response_cards(
        mode="customer",
        answer="Cửa hàng Công Nghệ Số TechZone hiện đang bán sản phẩm này.",
        product_ids=[],
        shop_ids=[],
        ctx=ctx,
        tools_used=["search_shops"],
    )
    assert [s.id for s in shops] == [shop.id]


def test_part4_guardrails_and_active_followup() -> None:
    assert normalize_attribute_value("color", "blue", user_message="Tìm áo màu xanh size M") == "xanh"
    assert normalize_attribute_value("color", "blue", user_message="Find blue shirt") == "blue"
    assert normalize_attribute_value("size", "M", user_message="Tìm áo size M") == "M"

    zero_note = build_zero_match_search_note(
        SearchProductsArgs(search="áo", attributes={"color": "xanh", "size": "M"})
    )
    assert zero_note is not None and "KHÔNG" in zero_note.upper()
    assert "total=0" in build_zero_low_stock_note(5)

    p1 = _product("Tai nghe Sony WH-1000XM5", "1800000")
    hint = build_agentic_followup_hint(
        user_message="Tìm tai nghe dùng để họp trực tuyến có micro dưới 2 triệu",
        product_items=[p1],
        already_inspected_ids=set(),
    )
    assert hint is not None and "get_product_detail" in hint and str(p1.id) in hint


def test_part1_selective_evidence_distiller() -> None:
    import asyncio

    stub = _StubDistillerLLM()
    distiller = EvidenceDistiller(stub, model="fast-model", enabled=True, min_chars=500)

    # Short search_products is NOT distilled (0 extra LLM calls)
    short_out = json.dumps({"page": 1, "items": [{"id": str(uuid4()), "name": "Tai nghe A"}]})
    assert not distiller.should_distill(
        tool_name="search_products", raw_output=short_out, user_message="Tìm tai nghe"
    )

    # Long get_product_detail IS distilled while locking numeric/ID fields
    pid = str(uuid4())
    detail_payload = {
        "id": pid,
        "name": "Tai nghe DemoSound ANC",
        "min_price": "1590000.00",
        "average_rating": 4.7,
        "description": "Tai nghe chống ồn chủ động ANC, pin 30 giờ. " * 25,
        "variants": [{"id": str(uuid4()), "sku": "DS-01", "price": "1590000.00", "available_quantity": 12}],
    }
    locked, narrative = split_locked_and_narrative("get_product_detail", detail_payload)
    assert locked["id"] == pid and locked["min_price"] == "1590000.00"
    assert "pin 30 giờ" in narrative

    raw = json.dumps(detail_payload, ensure_ascii=False)
    calls = [SimpleNamespace(name="get_product_detail", call_id="c1")]
    outputs = [{"type": "function_call_output", "call_id": "c1", "output": raw}]
    trace = TurnTrace(conversation_id="conv-1", prompt_version="v2.0", model="test-model")
    distilled_outputs = asyncio.run(
        distiller.distill_batch(
            calls=calls,
            outputs=outputs,
            user_message="Tai nghe này pin lâu và họp online có micro không?",
            state=ConversationState(),
            trace=trace,
        )
    )
    parsed = json.loads(distilled_outputs[0]["output"])
    assert stub.calls == 1
    assert trace.input_tokens == 320 and trace.output_tokens == 80 and trace.cached_tokens == 100
    assert any(s.name == "llm.distiller.get_product_detail" for s in trace.spans)
    assert parsed["id"] == pid
    assert parsed["min_price"] == "1590000.00"
    assert parsed["evidence_mode"] == "distilled_reason_in_documents"
    assert any(c["status"] == "not_mentioned" for c in parsed["distilled_evidence"]["criteria_check"])

    # Summarizer usage is also merged into TurnTrace with its own llm.summarizer span
    sum_llm = _StubDistillerLLM(
        json.dumps({"running_summary": "Khách tìm tai nghe.", "pinned_facts": ["Ngân sách 2 triệu"]})
    )
    summarizer = ConversationSummarizer(sum_llm, model="fast-model", keep_recent=4, batch_size=2)
    history = [StoredMessage(role="user" if i % 2 == 0 else "assistant", content=f"msg {i}") for i in range(6)]
    asyncio.run(
        summarizer.maybe_summarize(
            history=history,
            user_message="Tiếp tục",
            answer="Đã rõ",
            state=ConversationState(),
            trace=trace,
        )
    )
    assert trace.input_tokens == 640 and trace.output_tokens == 160 and trace.cached_tokens == 200
    assert any(s.name == "llm.summarizer" for s in trace.spans)

    # Timeout falls back safely to raw output
    failing = EvidenceDistiller(_StubDistillerLLM(fail=True), model="fast-model", enabled=True, min_chars=100)
    fallback = asyncio.run(
        failing.distill_batch(
            calls=calls,
            outputs=outputs,
            user_message="Có micro không?",
            state=ConversationState(),
        )
    )
    assert fallback[0]["output"] == raw
