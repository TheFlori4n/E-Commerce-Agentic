"""Retriever protocol and HTTP adapter for live ecom-backend baseline evaluation."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Protocol, Self

import httpx


@dataclass(frozen=True)
class RetrievalResponse:
    ranked_ids: list[str]
    ranked_titles: list[str]
    total_returned: int
    latency_ms: float


class Retriever(Protocol):
    name: str

    def retrieve(self, query: str, *, top_k: int = 20) -> RetrievalResponse: ...


class HttpBackendRetriever:
    """Evaluates live GET /api/v1/products?search=...&search_mode=<mode>."""

    def __init__(
        self,
        base_url: str,
        search_mode: str,
        *,
        name: str | None = None,
        timeout: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.name = name or search_mode
        self._search_mode = search_mode
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def retrieve(self, query: str, *, top_k: int = 20) -> RetrievalResponse:
        start = time.perf_counter()
        resp = self._client.get(
            "/products",
            params={
                "search": query,
                "search_mode": self._search_mode,
                "page": 1,
                "page_size": top_k,
                "sort": "newest",
            },
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        resp.raise_for_status()
        payload = resp.json()
        items = payload.get("items") or []
        return RetrievalResponse(
            ranked_ids=[str(item["id"]) for item in items[:top_k]],
            ranked_titles=[str(item.get("name", "")) for item in items[:top_k]],
            total_returned=int(payload.get("total", len(items))),
            latency_ms=elapsed_ms,
        )
