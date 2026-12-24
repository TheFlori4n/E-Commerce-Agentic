"""Marketplace category taxonomy, shop registry, brand inference, and pure domain helpers."""

from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class CategorySpec:
    num: int
    category_id: str
    name: str
    default_shop_id: str
    min_price_vnd: int
    max_price_vnd: int
    image_url: str


CATEGORIES: dict[int, CategorySpec] = {
    1: CategorySpec(1, "00000003-0000-0000-0005-000000000001", "Điện Thoại & Phụ Kiện", "00000003-0000-0000-0004-000000000001", 90000, 28000000, "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?auto=format&fit=crop&w=800&q=80"),
    2: CategorySpec(2, "00000003-0000-0000-0005-000000000002", "Máy Tính & Laptop", "00000003-0000-0000-0004-000000000001", 180000, 38000000, "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?auto=format&fit=crop&w=800&q=80"),
    3: CategorySpec(3, "00000003-0000-0000-0005-000000000003", "Điện Tử & Thiết Bị Âm Thanh", "00000003-0000-0000-0004-000000000005", 120000, 12000000, "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=800&q=80"),
    4: CategorySpec(4, "00000003-0000-0000-0005-000000000004", "Thời Trang Nam", "00000003-0000-0000-0004-000000000003", 150000, 2800000, "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=800&q=80"),
    5: CategorySpec(5, "00000003-0000-0000-0005-000000000005", "Thời Trang Nữ", "00000003-0000-0000-0004-000000000003", 150000, 2800000, "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=800&q=80"),
    6: CategorySpec(6, "00000003-0000-0000-0005-000000000006", "Thiết Bị Gia Dụng", "00000003-0000-0000-0004-000000000002", 250000, 9500000, "https://images.unsplash.com/photo-1556911220-e15b29be8c8f?auto=format&fit=crop&w=800&q=80"),
    7: CategorySpec(7, "00000003-0000-0000-0005-000000000007", "Nhà Cửa & Đời Sống", "00000003-0000-0000-0004-000000000008", 95000, 3500000, "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=800&q=80"),
    8: CategorySpec(8, "00000003-0000-0000-0005-000000000008", "Thể Thao & Dã Ngoại", "00000003-0000-0000-0004-000000000006", 120000, 4200000, "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=800&q=80"),
    9: CategorySpec(9, "00000003-0000-0000-0005-000000000009", "Mỹ Phẩm & Sắc Đẹp", "00000003-0000-0000-0004-000000000007", 65000, 1200000, "https://images.unsplash.com/photo-1612817288484-6f916006741a?auto=format&fit=crop&w=800&q=80"),
    10: CategorySpec(10, "00000003-0000-0000-0005-000000000010", "Sách & Văn Phòng Phẩm", "00000003-0000-0000-0004-000000000009", 45000, 650000, "https://images.unsplash.com/photo-1544947950-fa07a98d237f?auto=format&fit=crop&w=800&q=80"),
}

SHOP_DIRECTORY: dict[str, tuple[str, str]] = {
    # shop_id: (shop_name, owner_email)
    "00000003-0000-0000-0004-000000000001": ("Công Nghệ Số TechZone", "mock.seller1@naoh.com"),
    "00000003-0000-0000-0004-000000000002": ("Thế Giới Điện Máy Pro", "mock.seller2@naoh.com"),
    "00000003-0000-0000-0004-000000000003": ("Thời Trang Trẻ GenZ Official", "mock.seller3@naoh.com"),
    "00000003-0000-0000-0004-000000000004": ("Gia Dụng Thông Minh SmartHome", "mock.seller4@naoh.com"),
    "00000003-0000-0000-0004-000000000005": ("Phụ Kiện Điện Tử CyberStore", "mock.seller5@naoh.com"),
    "00000003-0000-0000-0004-000000000006": ("Thể Thao & Dã Ngoại ActiveLife", "mock.seller6@naoh.com"),
    "00000003-0000-0000-0004-000000000007": ("Mỹ Phẩm & Sắc Đẹp PureGlow", "mock.seller7@naoh.com"),
    "00000003-0000-0000-0004-000000000008": ("Nội Thất & Decor LivingSpace", "mock.seller8@naoh.com"),
    "00000003-0000-0000-0004-000000000009": ("Sách & Văn Phòng Phẩm Minh Trí", "mock.seller9@naoh.com"),
    "00000003-0000-0000-0004-000000000010": ("Bách Hóa Tiện Lợi DailyMart", "mock.seller10@naoh.com"),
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


def slugify_vietnamese(text: str, max_len: int = 200) -> str:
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


def pick_cohort_category(rng: random.Random, cohort_num: int) -> CategorySpec:
    affinities = COHORT_AFFINITY.get(cohort_num, (cohort_num,))
    roll = rng.random()
    if roll < 0.70:
        cat_num = affinities[0]
    elif roll < 0.90 and len(affinities) > 1:
        cat_num = affinities[1]
    else:
        cat_num = rng.randint(1, len(CATEGORIES))
    return CATEGORIES[cat_num]
