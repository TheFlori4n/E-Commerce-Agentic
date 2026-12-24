"""Pure JSON extraction, flattening, and sanitization helpers for LLM payloads."""

from __future__ import annotations

import json
import re
from typing import Any

HTML_TAG_RE = re.compile(r"<[^>]+>")
FORBIDDEN_WORDS_RE = re.compile(r"\b(mock|demo|sample|synthetic|giả lập|thử nghiệm)\b", re.IGNORECASE)
CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def strip_clean(text: object) -> str:
    cleaned = HTML_TAG_RE.sub(" ", str(text or ""))
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_json_object(raw_content: str) -> dict[str, Any]:
    cleaned = CODE_FENCE_RE.sub("", raw_content.strip()).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        data = json.loads(cleaned[start : end + 1])
    if not isinstance(data, dict):
        raise TypeError("LLM JSON payload must be an object")
    return data


def flatten_fields(data: dict[str, Any]) -> dict[str, Any]:
    merged = dict(data)
    for key in ("customer", "profile", "user", "address", "shipping_address", "data"):
        nested = data.get(key)
        if isinstance(nested, dict):
            for k, v in nested.items():
                merged.setdefault(k, v)
    return merged


def first_clean(data: dict[str, Any], *keys: str, default: str = "") -> str:
    for key in keys:
        val = strip_clean(data.get(key))
        if val:
            return val
    return default


def parse_vnd(raw: object, default: int) -> int:
    if isinstance(raw, (int, float)):
        return round(float(raw))
    digits = re.sub(r"\D", "", str(raw or ""))
    return int(digits) if digits else default


def sanitize_attrs(raw: Any, fallback: dict[str, str]) -> dict[str, str]:
    if not isinstance(raw, dict):
        return dict(fallback)
    out = {strip_clean(k)[:40]: strip_clean(v)[:80] for k, v in raw.items() if str(k).strip() and str(v).strip()}
    return out or dict(fallback)
