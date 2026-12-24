"""Lightweight deterministic post-verifier for response cards & strict bounds (Part 3)."""

from __future__ import annotations

from uuid import UUID

from app.application.constraint_tracker import apply_strict_price_bound
from app.application.tool_registry import ToolContext
from app.domain.catalog import ProductCard, ShopCard
from app.domain.chat import ChatMode

_SHOP_TOOLS: frozenset[str] = frozenset({"search_shops", "get_my_shops"})
_PRODUCT_TOOLS: frozenset[str] = frozenset({
    "search_products",
    "get_product_detail",
    "get_recommendations",
    "compare_products",
})


def reconcile_response_cards(
    *,
    mode: ChatMode,
    answer: str,
    product_ids: list[UUID],
    shop_ids: list[UUID],
    ctx: ToolContext,
    tools_used: list[str],
) -> tuple[list[ProductCard], list[ShopCard]]:
    """Verify & repair selected product/shop cards deterministically (<5ms, zero extra LLM calls)."""
    used_set = set(tools_used)
    answer_lower = answer.lower()

    selected_products = [
        ctx.products[pid] for pid in dict.fromkeys(product_ids) if pid in ctx.products
    ]
    if (
        mode == "customer"
        and not product_ids
        and not selected_products
        and ctx.products
        and (used_set & _PRODUCT_TOOLS)
    ):
        mentioned = [
            prod for prod in ctx.products.values() if prod.name.lower() in answer_lower
        ]
        if mentioned:
            selected_products = mentioned[:8]

    if mode == "customer" and selected_products:
        selected_products = apply_strict_price_bound(
            selected_products,
            ctx.state.filters,
            ctx.state.working_constraints,
        )

    selected_shops = [
        ctx.shops[sid] for sid in dict.fromkeys(shop_ids) if sid in ctx.shops
    ]
    if not shop_ids and not selected_shops and ctx.shops and (used_set & _SHOP_TOOLS):
        mentioned_shops = [
            shop for shop in ctx.shops.values() if shop.name.lower() in answer_lower
        ]
        if mentioned_shops:
            selected_shops = mentioned_shops[:8]

    return selected_products, selected_shops
