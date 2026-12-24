"""Deterministic per-turn structured constraint tracker (Part 2)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any

from app.domain.catalog import CatalogPage, ProductCard, SearchProductsArgs
from app.domain.chat import ChatMode, ConversationState, WorkingConstraints

_STRICT_LT_RE = re.compile(
    r"(?:dưới|nhỏ hơn|ít hơn|rẻ hơn|thấp hơn|<)\s*"
    r"(\d+(?:[.,]\d+)?)\s*(triệu|tr\b|nghìn|ngàn|k\b|đ\b|₫|vnd\b|vnđ\b)?",
    re.IGNORECASE,
)
_INCLUSIVE_MAX_RE = re.compile(
    r"(?:tối đa|không quá|trở xuống|<=|tầm|khoảng)\s*"
    r"(\d+(?:[.,]\d+)?)\s*(triệu|tr\b|nghìn|ngàn|k\b|đ\b|₫|vnd\b|vnđ\b)?",
    re.IGNORECASE,
)
_CLEAR_PRICE_RE = re.compile(
    r"(?:bỏ|xóa|gỡ|hủy|không cần)\s+(?:giới hạn\s+)?(?:giá|ngân sách|mức giá)",
    re.IGNORECASE,
)
_LOW_STOCK_THRESHOLD_RE = re.compile(
    r"(?:ngưỡng(?:\s+cảnh báo)?(?:\s+tồn kho)?|tồn kho)\s*"
    r"(?:là\s+|theo\s+|ở\s+|mức\s+)?(?:dưới|nhỏ hơn|tối đa|<=|<)?\s*(\d{1,4})\b",
    re.IGNORECASE,
)

_HEAD_CATEGORY_TERMS = (
    "laptop", "điện thoại", "tai nghe", "giày", "đồng hồ",
    "máy tính bảng", "bàn phím", "chuột", "loa",
)


def _parse_vnd_amount(num_str: str, unit: str | None) -> Decimal | None:
    cleaned = num_str.strip()
    unit_norm = (unit or "").strip().lower()
    if unit_norm in ("triệu", "tr"):
        try:
            return Decimal(cleaned.replace(",", ".")) * Decimal(1_000_000)
        except InvalidOperation:
            return None
    if unit_norm in ("nghìn", "ngàn", "k"):
        try:
            return Decimal(cleaned.replace(",", ".")) * Decimal(1_000)
        except InvalidOperation:
            return None
    digits = re.sub(r"[.,]", "", cleaned)
    if digits.isdigit():
        val = Decimal(digits)
        return val if val >= 1000 else None
    return None


def update_constraints_from_user_message(
    message: str,
    *,
    mode: ChatMode,
    state: ConversationState,
) -> ConversationState:
    """Deterministically extract strict price ops & seller threshold from latest user turn."""
    wc = state.working_constraints
    updates: dict[str, Any] = {}

    if mode == "customer":
        if _CLEAR_PRICE_RE.search(message):
            updates["price_op"] = "lte"
            updates["strict_max_price"] = None
        else:
            inc_match = _INCLUSIVE_MAX_RE.search(message)
            lt_match = _STRICT_LT_RE.search(message)
            if lt_match and not inc_match:
                amount = _parse_vnd_amount(lt_match.group(1), lt_match.group(2))
                if amount is not None:
                    updates["price_op"] = "lt"
                    updates["strict_max_price"] = amount
            elif inc_match:
                updates["price_op"] = "lte"
                updates["strict_max_price"] = None
    elif mode == "seller":
        thresh_match = _LOW_STOCK_THRESHOLD_RE.search(message)
        if thresh_match:
            val = int(thresh_match.group(1))
            if 0 <= val <= 1000:
                updates["custom_low_stock_threshold"] = val

    if not updates:
        return state
    next_wc: WorkingConstraints = wc.model_copy(update=updates)
    return state.model_copy(update={"working_constraints": next_wc})


def reconcile_search_constraints(
    *,
    update_fields: dict[str, Any],
    clear_filters: frozenset[str],
    reset_all: bool,
    state: ConversationState,
) -> tuple[dict[str, Any], WorkingConstraints]:
    """Preserve `core_intent` when removing unrelated filters; reset cleanly on topic switch."""
    wc = state.working_constraints
    merged_updates = dict(update_fields)

    if reset_all:
        new_intent = merged_updates.get("search")
        next_wc = WorkingConstraints(
            core_intent=str(new_intent).strip() if isinstance(new_intent, str) and new_intent.strip() else None,
            price_op=wc.price_op if "max_price" in merged_updates else "lte",
            strict_max_price=wc.strict_max_price if "max_price" in merged_updates else None,
            custom_low_stock_threshold=wc.custom_low_stock_threshold,
        )
        return merged_updates, next_wc

    # Removing max_price clears strict_max_price, but NEVER wipes out core_intent/search.
    next_price_op = wc.price_op
    next_strict_max = wc.strict_max_price
    if "max_price" in clear_filters:
        next_price_op = "lte"
        next_strict_max = None

    new_search = merged_updates.get("search")
    if isinstance(new_search, str) and new_search.strip():
        next_intent = new_search.strip()
    elif "search" not in clear_filters and not state.filters.search and wc.core_intent:
        merged_updates["search"] = wc.core_intent
        next_intent = wc.core_intent
    else:
        next_intent = state.filters.search or wc.core_intent

    next_wc = wc.model_copy(
        update={
            "core_intent": next_intent,
            "price_op": next_price_op,
            "strict_max_price": next_strict_max,
        }
    )
    return merged_updates, next_wc


def apply_strict_price_bound(
    items: list[ProductCard],
    filters: SearchProductsArgs,
    constraints: WorkingConstraints,
) -> list[ProductCard]:
    """Enforce strict `< max_price` when user said 'dưới X'."""
    if constraints.price_op != "lt":
        return items
    limit = constraints.strict_max_price or filters.max_price
    if limit is None:
        return items
    return [item for item in items if item.min_price < limit]


def detect_head_category_term(search: str | None) -> str | None:
    if not search:
        return None
    lowered = " ".join(search.lower().split())
    for term in _HEAD_CATEGORY_TERMS:
        if lowered == term or lowered.startswith(f"{term} "):
            return term
    return None


_ACCESSORY_PREFIXES: dict[str, tuple[str, ...]] = {
    "laptop": ("túi", "đế", "giá đỡ", "balo", "cặp", "miếng dán", "cáp", "sạc", "hub", "dock", "bàn phím", "chuột", "quạt tản nhiệt"),
    "điện thoại": ("ốp", "kính cường lực", "miếng dán", "cáp", "sạc", "giá đỡ", "gậy", "túi"),
    "tai nghe": ("hộp đựng", "ốp", "đệm tai", "dây", "cáp"),
}


def filter_matching_head_items(
    items: list[ProductCard],
    head_term: str,
) -> list[ProductCard]:
    """Keep items matching the head category term while excluding accessory prefixes."""
    prefixes = _ACCESSORY_PREFIXES.get(head_term, ())
    matched = [
        item
        for item in items
        if head_term in item.name.lower()
        and not any(item.name.lower().startswith(pref) for pref in prefixes)
    ]
    return matched if matched else items


def rebuild_catalog_page(
    result: CatalogPage | list[ProductCard],
    items: list[ProductCard],
) -> CatalogPage | list[ProductCard]:
    if isinstance(result, CatalogPage):
        if len(items) == len(result.items):
            return result
        return result.model_copy(
            update={
                "items": items,
                "total": min(result.total, len(items)) if result.total_pages <= 1 else result.total,
            }
        )
    return items
