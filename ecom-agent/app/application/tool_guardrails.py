"""Pre-execution tool-argument guardrails & active multi-step search hints (Part 4)."""

from __future__ import annotations

import json
import re

from app.domain.catalog import ProductCard, SearchProductsArgs

_EN_TO_VN_COLORS: dict[str, str] = {
    "blue": "xanh",
    "navy": "xanh navy",
    "dark blue": "xanh dương",
    "light blue": "xanh nhạt",
    "green": "xanh lá",
    "red": "đỏ",
    "black": "đen",
    "white": "trắng",
    "yellow": "vàng",
    "gold": "vàng",
    "pink": "hồng",
    "gray": "xám",
    "grey": "xám",
    "silver": "bạc",
    "brown": "nâu",
    "purple": "tím",
    "orange": "cam",
    "beige": "be",
}

_EN_TO_VN_MATERIALS: dict[str, str] = {
    "leather": "da",
    "metal": "kim loại",
    "plastic": "nhựa",
    "wood": "gỗ",
    "glass": "thủy tinh",
    "ceramic": "gốm",
    "fabric": "vải",
    "silk": "lụa",
    "wool": "len",
}

_DEEP_SPEC_QUERY_RE = re.compile(
    r"(?:micro|mic\b|họp(?:\s+trực tuyến|\s+online)?|chống nước|chống ồn|giữ ấm|mưa|lạnh|"
    r"học\s+(?:python|lập trình|tiếng anh)|pin\s+(?:lâu|trâu|mấy|bao lâu)|"
    r"thông số|chi tiết|mô tả|chất liệu|phù hợp(?:\s+để)?|có\s+\w+\s+không|"
    r"đánh giá|review|người mua|chê|khen|ưu nhược điểm)",
    re.IGNORECASE,
)

_REVIEW_QUERY_RE = re.compile(
    r"(?:đánh giá|review|nhận xét|người mua|phản hồi|chê|khen)",
    re.IGNORECASE,
)


def normalize_attribute_value(key: str, value: str, *, user_message: str = "") -> str:
    """Prevent English translation drift on Vietnamese color/material attribute values."""
    cleaned = value.strip()
    lowered = " ".join(cleaned.lower().split())
    msg_lower = user_message.lower()

    if key == "color" and lowered in _EN_TO_VN_COLORS and lowered not in msg_lower:
        return _EN_TO_VN_COLORS[lowered]
    if key == "material" and lowered in _EN_TO_VN_MATERIALS and lowered not in msg_lower:
        return _EN_TO_VN_MATERIALS[lowered]
    return cleaned


def build_zero_match_search_note(filters: SearchProductsArgs) -> str | None:
    """Return strict guidance when a hard-filtered search returns 0 products."""
    active_hard: list[str] = []
    if filters.brand:
        active_hard.append(f"brand={filters.brand}")
    if filters.attributes:
        active_hard.append(f"attributes={filters.attributes}")
    if filters.max_price is not None:
        active_hard.append(f"max_price={filters.max_price}")
    if filters.min_price is not None:
        active_hard.append(f"min_price={filters.min_price}")
    if filters.category_id is not None:
        active_hard.append(f"category_id={filters.category_id}")
    if filters.shop_id is not None:
        active_hard.append(f"shop_id={filters.shop_id}")
    if filters.in_stock is True:
        active_hard.append("in_stock=true")
    if not active_hard:
        return None
    joined = ", ".join(active_hard)
    return (
        f"Không có sản phẩm nào khớp đúng toàn bộ bộ lọc cứng hiện tại ({joined}). "
        "Hãy báo rõ cho người dùng là hiện chưa tìm thấy sản phẩm khớp đủ điều kiện; "
        "TUYỆT ĐỐI không tự ý xóa brand, attributes hoặc max_price để tìm lại trừ khi người dùng đồng ý."
    )


def build_zero_low_stock_note(threshold: int) -> str:
    return (
        f"Danh sách SKU sắp hết hàng (threshold={threshold}) hiện trống (total=0). "
        "Hãy thông báo rõ hiện không có SKU nào dưới ngưỡng này; "
        "KHÔNG tự ý chọn SKU còn nhiều hàng từ danh sách sản phẩm chung để đề xuất nhập kho."
    )


def build_agentic_followup_hint(
    *,
    user_message: str,
    product_items: list[ProductCard],
    already_inspected_ids: set[str],
    wants_reviews: bool = False,
) -> str | None:
    """Active multi-step search hint (Search-o1): prompt Round-2 detail/review lookup."""
    if not product_items or not _DEEP_SPEC_QUERY_RE.search(user_message):
        return None
    candidates = [
        item for item in product_items[:3] if str(item.id) not in already_inspected_ids
    ]
    if not candidates:
        return None
    ids_text = ", ".join(f"{item.name} ({item.id})" for item in candidates)
    review_clause = (
        " và get_product_reviews"
        if wants_reviews or _REVIEW_QUERY_RE.search(user_message)
        else ""
    )
    return (
        "CẢNH BÁO THIẾU BẰNG CHỨNG CHI TIẾT: Kết quả search_products chỉ có tên, giá và biến thể, "
        "CHƯA có mô tả chi tiết hay thông số kỹ thuật để xác nhận yêu cầu cụ thể của khách. "
        f"Hãy gọi song song get_product_detail{review_clause} cho các ứng viên hàng đầu [{ids_text}] "
        "trước khi kết luận. Nếu sau khi xem chi tiết vẫn không thấy xác nhận tính năng khách hỏi, "
        "hãy nói rõ dữ liệu sản phẩm chưa đề cập tính năng đó thay vì suy diễn."
    )


def inject_json_note(raw_json: str, field_name: str, note: str) -> str:
    """Attach a concise guidance field to a JSON object tool output safely."""
    try:
        parsed = json.loads(raw_json)
    except (json.JSONDecodeError, TypeError):
        return raw_json
    if not isinstance(parsed, dict):
        return raw_json
    return json.dumps({**parsed, field_name: note}, ensure_ascii=False, separators=(",", ":"))
