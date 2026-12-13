"""Shared category metadata, brand inference, slug helper, and cohort affinities."""

from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass

CATEGORY_META: dict[int, tuple[str, str, int, int, int]] = {
    # num: (category_uuid, name, default_shop_num, min_price_vnd, max_price_vnd)
    1: ("00000003-0000-0000-0005-000000000001", "Điện Thoại & Phụ Kiện", 1, 90000, 28000000),
    2: ("00000003-0000-0000-0005-000000000002", "Máy Tính & Laptop", 1, 180000, 38000000),
    3: ("00000003-0000-0000-0005-000000000003", "Điện Tử & Thiết Bị Âm Thanh", 5, 120000, 12000000),
    4: ("00000003-0000-0000-0005-000000000004", "Thời Trang Nam", 3, 150000, 2800000),
    5: ("00000003-0000-0000-0005-000000000005", "Thời Trang Nữ", 3, 150000, 2800000),
    6: ("00000003-0000-0000-0005-000000000006", "Thiết Bị Gia Dụng", 2, 250000, 9500000),
    7: ("00000003-0000-0000-0005-000000000007", "Nhà Cửa & Đời Sống", 8, 95000, 3500000),
    8: ("00000003-0000-0000-0005-000000000008", "Thể Thao & Dã Ngoại", 6, 120000, 4200000),
    9: ("00000003-0000-0000-0005-000000000009", "Mỹ Phẩm & Sắc Đẹp", 7, 65000, 1200000),
    10: ("00000003-0000-0000-0005-000000000010", "Sách & Văn Phòng Phẩm", 9, 45000, 650000),
}

SHOP_NAMES: dict[str, str] = {
    "00000003-0000-0000-0004-000000000001": "Công Nghệ Số TechZone",
    "00000003-0000-0000-0004-000000000002": "Thế Giới Điện Máy Pro",
    "00000003-0000-0000-0004-000000000003": "Thời Trang Trẻ GenZ Official",
    "00000003-0000-0000-0004-000000000004": "Gia Dụng Thông Minh SmartHome",
    "00000003-0000-0000-0004-000000000005": "Phụ Kiện Điện Tử CyberStore",
    "00000003-0000-0000-0004-000000000006": "Thể Thao & Dã Ngoại ActiveLife",
    "00000003-0000-0000-0004-000000000007": "Mỹ Phẩm & Sắc Đẹp PureGlow",
    "00000003-0000-0000-0004-000000000008": "Nội Thất & Decor LivingSpace",
    "00000003-0000-0000-0004-000000000009": "Sách & Văn Phòng Phẩm Minh Trí",
    "00000003-0000-0000-0004-000000000010": "Bách Hóa Tiện Lợi DailyMart",
}

CAT_IMAGES: dict[int, str] = {
    1: "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?auto=format&fit=crop&w=800&q=80",
    2: "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?auto=format&fit=crop&w=800&q=80",
    3: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=800&q=80",
    4: "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=800&q=80",
    5: "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=800&q=80",
    6: "https://images.unsplash.com/photo-1556911220-e15b29be8c8f?auto=format&fit=crop&w=800&q=80",
    7: "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=800&q=80",
    8: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=800&q=80",
    9: "https://images.unsplash.com/photo-1612817288484-6f916006741a?auto=format&fit=crop&w=800&q=80",
    10: "https://images.unsplash.com/photo-1544947950-fa07a98d237f?auto=format&fit=crop&w=800&q=80",
}

BRAND_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("iphone", "00000003-0000-0000-0006-000000000001"),
    ("apple", "00000003-0000-0000-0006-000000000001"),
    ("macbook", "00000003-0000-0000-0006-000000000001"),
    ("samsung", "00000003-0000-0000-0006-000000000002"),
    ("galaxy", "00000003-0000-0000-0006-000000000002"),
    ("sony", "00000003-0000-0000-0006-000000000003"),
    ("xiaomi", "00000003-0000-0000-0006-000000000004"),
    ("redmi", "00000003-0000-0000-0006-000000000004"),
    ("asus", "00000003-0000-0000-0006-000000000005"),
    ("nike", "00000003-0000-0000-0006-000000000006"),
    ("adidas", "00000003-0000-0000-0006-000000000007"),
    ("uniqlo", "00000003-0000-0000-0006-000000000008"),
    ("philips", "00000003-0000-0000-0006-000000000009"),
    ("logitech", "00000003-0000-0000-0006-000000000010"),
)

COHORT_AFFINITY: dict[int, tuple[int, ...]] = {
    1: (1, 3, 2),
    2: (2, 1, 3),
    3: (3, 1, 2),
    4: (4, 8, 5),
    5: (5, 9, 4),
    6: (6, 7, 2),
    7: (7, 6, 10),
    8: (8, 4, 3),
    9: (9, 5, 7),
    10: (10, 2, 7),
}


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


def slugify_simple(text: str, max_len: int = 200) -> str:
    s = text.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s[:max_len].strip("-") or "san-pham"


def infer_brand_id(product_name: str) -> str | None:
    lowered = product_name.lower()
    for keyword, brand_id in BRAND_KEYWORDS:
        if keyword in lowered:
            return brand_id
    return None


def pick_cohort_category(rng: random.Random, cohort_num: int) -> int:
    affinities = COHORT_AFFINITY.get(cohort_num, (cohort_num,))
    roll = rng.random()
    if roll < 0.70:
        return affinities[0]
    if roll < 0.90 and len(affinities) > 1:
        return affinities[1]
    return rng.randint(1, 10)
