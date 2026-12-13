"""OpenAI-compatible LLM generator producing validated Vietnamese e-commerce payloads."""

from __future__ import annotations

import json
import re
from typing import Any, Self

import httpx

from sim.generators import (
    CAT_IMAGES,
    CATEGORY_META,
    GeneratedProduct,
    infer_brand_id,
    slugify_simple,
)

HTML_TAG_RE = re.compile(r"<[^>]+>")
FORBIDDEN_WORDS_RE = re.compile(r"\b(mock|demo|sample|synthetic|giả lập|thử nghiệm)\b", re.IGNORECASE)
CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def _strip_clean(text: str) -> str:
    cleaned = HTML_TAG_RE.sub(" ", str(text or ""))
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_json_content(raw_content: str) -> dict[str, Any]:
    cleaned = CODE_FENCE_RE.sub("", raw_content.strip()).strip()
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise TypeError("LLM response JSON must be an object")
    return data


def _sanitize_attrs(raw: Any, fallback: dict[str, str]) -> dict[str, str]:
    if not isinstance(raw, dict):
        return dict(fallback)
    out = {_strip_clean(str(k))[:40]: _strip_clean(str(v))[:80] for k, v in raw.items() if str(k).strip() and str(v).strip()}
    return out or dict(fallback)


class LLMDataGenerator:
    """Generates authentic Vietnamese catalog items, customers, reviews, chats, and shop apps via LLM."""

    def __init__(
        self,
        api_base: str,
        api_key: str,
        model: str,
        *,
        timeout: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._api_base = api_base.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=self._api_base, timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _chat_json(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.85) -> dict[str, Any]:
        if not self._api_key:
            raise RuntimeError("Missing LLM API key. Set SIM_LLM_API_KEY (or OPENAI_API_KEY) before running live simulation.")
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self._model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        last_err: Exception | None = None
        for _ in range(2):
            resp = self._client.post("/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            try:
                return _parse_json_content(content)
            except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
                last_err = exc
        raise ValueError(f"LLM did not return valid JSON object: {last_err}")

    def generate_product(self, category_num: int, *, avoid_names: list[str] | None = None) -> GeneratedProduct:
        cat_uuid, cat_name, shop_num, min_p, max_p = CATEGORY_META[category_num]
        shop_uuid = f"00000003-0000-0000-0004-0000000000{shop_num:02d}"
        avoid_hint = ", ".join((avoid_names or [])[-15:]) or "không có"
        data = self._chat_json(
            "Bạn là chuyên gia nội dung sàn thương mại điện tử Việt Nam (như Tiki/Shopee Mall). "
            "Chỉ trả về đúng 1 JSON object tiếng Việt, tuyệt đối không dùng chữ demo/mock/mẫu/giả lập/HTML.",
            f"Tạo 1 sản phẩm thực tế thuộc danh mục '{cat_name}', giá VND trong khoảng {min_p}-{max_p}. "
            f"Không trùng tên với: {avoid_hint}. Trả JSON có các khóa: "
            "name (15-200 ký tự, tên sản phẩm chuẩn), description (220-600 ký tự, nêu rõ tổng quan, điểm nổi bật, thông số/chất liệu và bảo hành), "
            "price (số nguyên VND), price_v2 (số nguyên VND), attr_v1 (object 2 khóa chuỗi), attr_v2 (object 2 khóa chuỗi).",
        )
        name = _strip_clean(data.get("name", ""))[:255]
        desc = _strip_clean(data.get("description", ""))
        if len(name) < 10 or len(desc) < 80 or FORBIDDEN_WORDS_RE.search(f"{name} {desc}"):
            raise ValueError(f"LLM generated invalid product fields: name={name!r}")
        price = max(min_p, min(max_p, round(float(data.get("price", min_p)))))
        price_v2 = max(min_p, min(max_p, round(float(data.get("price_v2", price)))))
        attr_v1 = _sanitize_attrs(data.get("attr_v1"), {"mau_sac": "Đen", "phien_ban": "Tiêu chuẩn"})
        attr_v2 = _sanitize_attrs(data.get("attr_v2"), {"mau_sac": "Trắng", "phien_ban": "Nâng cấp"})
        return GeneratedProduct(
            category_num=category_num,
            category_id=cat_uuid,
            shop_id=shop_uuid,
            brand_id=infer_brand_id(name),
            name=name,
            slug_base=slugify_simple(name),
            description=desc,
            price=price,
            price_v2=price_v2,
            attr_v1=attr_v1,
            attr_v2=attr_v2,
            image_url=CAT_IMAGES[category_num],
        )

    def generate_customer_profile(self) -> tuple[str, dict[str, object]]:
        data = self._chat_json(
            "Chỉ trả về 1 JSON object tiếng Việt cho hồ sơ khách hàng mua sắm tại Việt Nam, không chứa từ mock/demo.",
            "Sinh JSON gồm: full_name (họ tên Việt Nam tự nhiên), phone (10 số bắt đầu 09 hoặc 03), "
            "province (tỉnh/thành Việt Nam), district (quận/huyện), ward (phường/xã), address_line (số nhà và tên đường thật).",
        )
        full_name = _strip_clean(data.get("full_name", ""))[:150]
        phone = re.sub(r"\D", "", str(data.get("phone", "")))[:12]
        if len(full_name) < 3 or len(phone) < 9:
            raise ValueError("LLM generated invalid customer profile")
        address: dict[str, object] = {
            "recipient_name": full_name,
            "recipient_phone": phone,
            "province": _strip_clean(data.get("province", "TP. Hồ Chí Minh"))[:100],
            "district": _strip_clean(data.get("district", "Quận 1"))[:100],
            "ward": _strip_clean(data.get("ward", "Phường Bến Nghé"))[:100],
            "address_line": _strip_clean(data.get("address_line", "Số 28 Đường Lê Lợi"))[:200],
            "is_default": True,
        }
        return full_name, address

    def generate_review(self, product_name: str, rating: int) -> str:
        data = self._chat_json(
            "Bạn là khách hàng Việt Nam viết đánh giá thật sau khi nhận hàng. Chỉ trả về JSON {\"comment\": \"...\"}.",
            f"Viết 1 đánh giá ngắn tự nhiên (20-250 ký tự) mức {rating}/5 sao cho sản phẩm '{product_name}'. Không dùng chữ demo/mock.",
        )
        comment = _strip_clean(data.get("comment", ""))[:1000]
        if len(comment) < 10 or FORBIDDEN_WORDS_RE.search(comment):
            raise ValueError("LLM generated invalid review comment")
        return comment

    def generate_shop_chat(self, shop_name: str, product_name: str | None = None) -> tuple[str, str]:
        topic = f" về sản phẩm '{product_name}'" if product_name else ""
        data = self._chat_json(
            "Chỉ trả về JSON {\"customer_message\": \"...\", \"seller_reply\": \"...\"} bằng tiếng Việt tự nhiên, không dùng demo/mock.",
            f"Tạo 1 lượt hỏi ngắn của khách hàng gửi shop '{shop_name}'{topic} và 1 câu trả lời lịch sự của chủ shop.",
        )
        c_msg = _strip_clean(data.get("customer_message", ""))[:500]
        s_msg = _strip_clean(data.get("seller_reply", ""))[:500]
        if len(c_msg) < 5 or len(s_msg) < 5:
            raise ValueError("LLM generated invalid shop chat messages")
        return c_msg, s_msg

    def generate_shop_application(self, suffix: int) -> dict[str, str]:
        data = self._chat_json(
            "Chỉ trả về JSON {\"shop_name\": \"...\", \"business_type\": \"individual\"|\"company\"} tiếng Việt, không dùng demo/mock.",
            "Tạo 1 tên gian hàng thương mại điện tử Việt Nam tự nhiên, chuyên nghiệp (10-60 ký tự).",
        )
        shop_name = _strip_clean(data.get("shop_name", ""))[:180]
        btype = str(data.get("business_type", "individual")).strip().lower()
        if len(shop_name) < 4:
            raise ValueError("LLM generated invalid shop_name")
        if btype not in ("individual", "company"):
            btype = "individual"
        return {"shop_name": shop_name, "slug": f"{slugify_simple(shop_name, 160)}-{suffix}", "business_type": btype}
