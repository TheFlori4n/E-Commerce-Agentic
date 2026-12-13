"""OpenAI-compatible LLM adapter implementing the ContentGenerator port."""

from __future__ import annotations

import json
import re
from typing import Any, Self

import httpx

from app.domain.errors import ContentValidationError, GatewayError, MissingConfigError
from app.domain.models import (
    AddressData,
    CustomerProfile,
    GeneratedProduct,
    ShopApplicationData,
    ShopChatTurn,
)
from app.domain.taxonomy import CategorySpec, infer_brand_id, slugify_vietnamese

HTML_TAG_RE = re.compile(r"<[^>]+>")
FORBIDDEN_WORDS_RE = re.compile(r"\b(mock|demo|sample|synthetic|giả lập|thử nghiệm)\b", re.IGNORECASE)
CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def _strip_clean(text: object) -> str:
    cleaned = HTML_TAG_RE.sub(" ", str(text or ""))
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_json_object(raw_content: str) -> dict[str, Any]:
    cleaned = CODE_FENCE_RE.sub("", raw_content.strip()).strip()
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise TypeError("LLM JSON payload must be an object")
    return data


def _sanitize_attrs(raw: Any, fallback: dict[str, str]) -> dict[str, str]:
    if not isinstance(raw, dict):
        return dict(fallback)
    out = {_strip_clean(k)[:40]: _strip_clean(v)[:80] for k, v in raw.items() if str(k).strip() and str(v).strip()}
    return out or dict(fallback)


class OpenAICompatibleContentGenerator:
    """Generates validated Vietnamese e-commerce domain objects via OpenAI-compatible chat API."""

    def __init__(
        self,
        api_base: str,
        api_key: str,
        model: str,
        *,
        timeout: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=api_base.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _chat_json(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.85) -> dict[str, Any]:
        if not self._api_key:
            raise MissingConfigError("SIM_LLM_API_KEY (or OPENAI_API_KEY) is required to call LLM.")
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
            try:
                resp = self._client.post("/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return _parse_json_object(content)
            except httpx.HTTPError as exc:
                raise GatewayError(f"LLM HTTP error: {exc}") from exc
            except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
                last_err = exc
        raise ContentValidationError(f"LLM did not return a valid JSON object: {last_err}")

    def generate_product(self, category: CategorySpec, *, avoid_names: list[str] | None = None) -> GeneratedProduct:
        avoid_hint = ", ".join((avoid_names or [])[-15:]) or "không có"
        data = self._chat_json(
            "Bạn là chuyên gia nội dung sàn thương mại điện tử Việt Nam (như Tiki/Shopee Mall). "
            "Chỉ trả về đúng 1 JSON object tiếng Việt, tuyệt đối không dùng chữ demo/mock/mẫu/giả lập/HTML.",
            f"Tạo 1 sản phẩm thực tế thuộc danh mục '{category.name}', giá VND trong khoảng "
            f"{category.min_price_vnd}-{category.max_price_vnd}. Không trùng tên với: {avoid_hint}. "
            "Trả JSON có các khóa: name (15-200 ký tự), description (220-600 ký tự gồm tổng quan, điểm nổi bật, "
            "thông số/chất liệu và bảo hành), price (số nguyên VND), price_v2 (số nguyên VND), "
            "attr_v1 (object 2 khóa chuỗi), attr_v2 (object 2 khóa chuỗi).",
        )
        name = _strip_clean(data.get("name"))[:255]
        desc = _strip_clean(data.get("description"))
        if len(name) < 10 or len(desc) < 80 or FORBIDDEN_WORDS_RE.search(f"{name} {desc}"):
            raise ContentValidationError(f"Invalid LLM product output: name={name!r}")
        price = max(category.min_price_vnd, min(category.max_price_vnd, round(float(data.get("price", category.min_price_vnd)))))
        price_v2 = max(category.min_price_vnd, min(category.max_price_vnd, round(float(data.get("price_v2", price)))))
        return GeneratedProduct(
            category_num=category.num,
            category_id=category.category_id,
            shop_id=category.default_shop_id,
            brand_id=infer_brand_id(name),
            name=name,
            slug_base=slugify_vietnamese(name),
            description=desc,
            price=price,
            price_v2=price_v2,
            attr_v1=_sanitize_attrs(data.get("attr_v1"), {"mau_sac": "Đen", "phien_ban": "Tiêu chuẩn"}),
            attr_v2=_sanitize_attrs(data.get("attr_v2"), {"mau_sac": "Trắng", "phien_ban": "Nâng cấp"}),
            image_url=category.image_url,
        )

    def generate_customer_profile(self) -> CustomerProfile:
        data = self._chat_json(
            "Chỉ trả về 1 JSON object tiếng Việt cho hồ sơ khách hàng mua sắm tại Việt Nam, không dùng mock/demo.",
            "Sinh JSON gồm: full_name (họ tên Việt Nam tự nhiên), phone (10 số bắt đầu 09 hoặc 03), "
            "province (tỉnh/thành), district (quận/huyện), ward (phường/xã), address_line (số nhà và tên đường).",
        )
        full_name = _strip_clean(data.get("full_name"))[:150]
        phone = re.sub(r"\D", "", str(data.get("phone", "")))[:12]
        if len(full_name) < 3 or len(phone) < 9:
            raise ContentValidationError("Invalid LLM customer profile")
        return CustomerProfile(
            full_name=full_name,
            address=AddressData(
                recipient_name=full_name,
                recipient_phone=phone,
                province=_strip_clean(data.get("province") or "TP. Hồ Chí Minh")[:100],
                district=_strip_clean(data.get("district") or "Quận 1")[:100],
                ward=_strip_clean(data.get("ward") or "Phường Bến Nghé")[:100],
                address_line=_strip_clean(data.get("address_line") or "Số 28 Đường Lê Lợi")[:200],
                is_default=True,
            ),
        )

    def generate_review(self, product_name: str, rating: int) -> str:
        data = self._chat_json(
            'Bạn là khách hàng Việt Nam viết đánh giá thật. Chỉ trả về JSON {"comment": "..."}.',
            f"Viết 1 đánh giá ngắn tự nhiên (20-250 ký tự) mức {rating}/5 sao cho sản phẩm '{product_name}'. Không dùng demo/mock.",
        )
        comment = _strip_clean(data.get("comment"))[:1000]
        if len(comment) < 10 or FORBIDDEN_WORDS_RE.search(comment):
            raise ContentValidationError("Invalid LLM review comment")
        return comment

    def generate_shop_chat(self, shop_name: str, product_name: str | None = None) -> ShopChatTurn:
        topic = f" về sản phẩm '{product_name}'" if product_name else ""
        data = self._chat_json(
            'Chỉ trả về JSON {"customer_message": "...", "seller_reply": "..."} tiếng Việt tự nhiên, không dùng demo/mock.',
            f"Tạo 1 câu hỏi ngắn của khách gửi shop '{shop_name}'{topic} và 1 câu trả lời lịch sự của chủ shop.",
        )
        c_msg = _strip_clean(data.get("customer_message"))[:500]
        s_msg = _strip_clean(data.get("seller_reply"))[:500]
        if len(c_msg) < 5 or len(s_msg) < 5:
            raise ContentValidationError("Invalid LLM shop chat turn")
        return ShopChatTurn(customer_message=c_msg, seller_reply=s_msg)

    def generate_shop_application(self, suffix: int) -> ShopApplicationData:
        data = self._chat_json(
            'Chỉ trả về JSON {"shop_name": "...", "business_type": "individual"|"company"} tiếng Việt, không dùng demo/mock.',
            "Tạo 1 tên gian hàng thương mại điện tử Việt Nam tự nhiên, chuyên nghiệp (10-60 ký tự).",
        )
        shop_name = _strip_clean(data.get("shop_name"))[:180]
        btype = str(data.get("business_type", "individual")).strip().lower()
        if len(shop_name) < 4:
            raise ContentValidationError("Invalid LLM shop name")
        return ShopApplicationData(
            shop_name=shop_name,
            slug=f"{slugify_vietnamese(shop_name, 160)}-{suffix}",
            business_type=btype if btype in ("individual", "company") else "individual",
        )
