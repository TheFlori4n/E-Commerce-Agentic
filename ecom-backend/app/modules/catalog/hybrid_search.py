"""Hybrid catalog search combining Vietnamese BM25F and pgvector HNSW cosine search via Weighted RRF."""

from __future__ import annotations

import logging
import math
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.catalog import repository
from app.modules.catalog.bm25_search import bm25f_rank_product_ids, normalize_catalog_query
from app.modules.catalog.embedding_cache import (
    QueryEmbeddingCache,
    get_query_embedding_cache,
    normalize_embedding_query,
)
from app.modules.catalog.embedding_client import EmbeddingClient
from app.modules.catalog.embedding_models import ProductEmbedding
from app.modules.catalog.score_fusion import (
    DEFAULT_P2_FUSION_CONFIG,
    fuse_hybrid_dbsf,
)

logger = logging.getLogger(__name__)
_CANDIDATE_POOL = 60
_MIN_COSINE_SIMILARITY = 0.20


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _vector_rank_product_scores(
    db: Session,
    query_vector: list[float],
    *,
    limit: int = _CANDIDATE_POOL,
) -> list[tuple[UUID, float]]:
    dialect = db.bind.dialect.name if db.bind is not None else "sqlite"
    if dialect == "postgresql":
        vec_literal = "[" + ",".join(f"{x:.8f}" for x in query_vector) + "]"
        rows = db.execute(
            text(
                """
                SELECT product_id, 1 - (embedding <=> CAST(:qvec AS vector)) AS sim
                FROM product_embeddings
                ORDER BY embedding <=> CAST(:qvec AS vector)
                LIMIT :lim
                """
            ),
            {"qvec": vec_literal, "lim": limit},
        ).all()
        return [
            (row[0], float(row[1]))
            for row in rows
            if row[1] is not None and float(row[1]) >= _MIN_COSINE_SIMILARITY
        ]

    # SQLite fallback (used in unit tests) computes cosine similarity in Python.
    rows = db.scalars(select(ProductEmbedding)).all()
    scored = [
        (row.product_id, _cosine_similarity(query_vector, row.embedding))
        for row in rows
    ]
    scored = [pair for pair in scored if pair[1] >= _MIN_COSINE_SIMILARITY]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:limit]


def _order_ranked_items(items: list, scores: dict[UUID, float], sort: str) -> list:
    """Order hydrated candidates by explicit user sort (with RRF tie-break), or pure RRF when default."""
    if sort == "price_asc":
        return sorted(items, key=lambda item: (item.min_price, -scores.get(item.id, 0.0)))
    if sort == "price_desc":
        return sorted(items, key=lambda item: (-item.min_price, -scores.get(item.id, 0.0)))
    if sort == "top_rated":
        return sorted(
            items,
            key=lambda item: (-item.average_rating, -item.review_count, -scores.get(item.id, 0.0)),
        )
    if sort == "best_selling":
        return sorted(
            items,
            key=lambda item: (-item.sold_count, -item.average_rating, -scores.get(item.id, 0.0)),
        )
    return sorted(items, key=lambda item: scores.get(item.id, 0.0), reverse=True)


def _paginate_ranked_candidates(
    db: Session,
    scores: dict[UUID, float],
    *,
    category_id: UUID | None,
    page: int,
    page_size: int,
    sort: str,
    min_price: Decimal | None,
    max_price: Decimal | None,
    min_rating: Decimal | None,
    min_sold: int | None,
    brand: str | None,
    attributes: dict[str, str] | None,
    in_stock: bool | None,
    shop_id: UUID | None,
):
    candidate_ids = list(scores.keys())
    if not candidate_ids:
        return {"items": [], "page": page, "page_size": page_size, "total": 0, "total_pages": 0}

    # Exact hard-filter hydration over the exact candidate set (never capped by an unrelated top-100 pool).
    hydrated = repository.public_products(
        db, category_id, None, 1, max(len(candidate_ids), 1), sort, min_price, max_price,
        min_rating, min_sold, brand, attributes, in_stock, shop_id,
        product_ids=candidate_ids,
    )
    ordered_items = _order_ranked_items(hydrated["items"], scores, sort)
    total = len(ordered_items)
    start = (page - 1) * page_size
    return {
        "items": ordered_items[start : start + page_size],
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": math.ceil(total / page_size) if total else 0,
    }


def hybrid_public_products(
    db: Session,
    category_id: UUID | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
    sort: str = "newest",
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    min_rating: Decimal | None = None,
    min_sold: int | None = None,
    brand: str | None = None,
    attributes: dict[str, str] | None = None,
    in_stock: bool | None = None,
    shop_id: UUID | None = None,
    *,
    search_mode: str = "hybrid",
    embedding_base_url: str | None = None,
    embedding_api_key: str | None = None,
    embedding_client: EmbeddingClient | None = None,
    query_cache: QueryEmbeddingCache | None = None,
):
    """Run P2 hybrid search (Query Normalization + 5-field BM25F + pgvector Query-Adaptive DBSF)."""
    cleaned_search = (search or "").strip()
    if search_mode == "keyword" or not cleaned_search:
        return repository.public_products(
            db, category_id, search, page, page_size, sort, min_price, max_price,
            min_rating, min_sold, brand, attributes, in_stock, shop_id,
        )

    effective_search = normalize_catalog_query(db, cleaned_search) or cleaned_search
    bm25_ranked = bm25f_rank_product_ids(
        db, effective_search, limit=_CANDIDATE_POOL, normalize=False
    )

    if search_mode == "bm25":
        if not bm25_ranked:
            return {"items": [], "page": page, "page_size": page_size, "total": 0, "total_pages": 0}
        bm25_scores = {pid: score for pid, score in bm25_ranked}
        return _paginate_ranked_candidates(
            db, bm25_scores,
            category_id=category_id, page=page, page_size=page_size, sort=sort,
            min_price=min_price, max_price=max_price, min_rating=min_rating,
            min_sold=min_sold, brand=brand, attributes=attributes,
            in_stock=in_stock, shop_id=shop_id,
        )

    settings = get_settings()
    embedder = embedding_client or EmbeddingClient.from_settings(
        base_url=embedding_base_url,
        api_key=embedding_api_key,
        read_timeout=settings.EMBEDDING_SEARCH_READ_TIMEOUT_SECONDS,
        use_shared_pool=True,
    )

    vec_ranked: list[tuple[UUID, float]] = []
    if embedder.is_configured:
        active_cache = query_cache if query_cache is not None else (
            get_query_embedding_cache() if embedding_client is None else None
        )
        try:
            if active_cache is not None:
                cache_key = (
                    str(getattr(embedder, "model", settings.EMBEDDING_MODEL)),
                    int(getattr(embedder, "dimensions", settings.EMBEDDING_DIMENSIONS)),
                    normalize_embedding_query(effective_search),
                )
                query_vector = active_cache.get_or_compute(
                    cache_key,
                    lambda: embedder.embed_text(effective_search),
                    wait_timeout=settings.EMBEDDING_SEARCH_READ_TIMEOUT_SECONDS + 1.0,
                )
            else:
                query_vector = embedder.embed_text(effective_search)
            vec_ranked = _vector_rank_product_scores(db, query_vector, limit=_CANDIDATE_POOL)
        except Exception as exc:
            logger.warning("Hybrid vector search unavailable; falling back to BM25F lexical: %s", exc)

    if not vec_ranked and not bm25_ranked:
        return repository.public_products(
            db, category_id, search, page, page_size, sort, min_price, max_price,
            min_rating, min_sold, brand, attributes, in_stock, shop_id,
        )

    scores = fuse_hybrid_dbsf(
        effective_search,
        bm25_ranked,
        vec_ranked,
        cfg=DEFAULT_P2_FUSION_CONFIG,
    )
    return _paginate_ranked_candidates(
        db, scores,
        category_id=category_id, page=page, page_size=page_size, sort=sort,
        min_price=min_price, max_price=max_price, min_rating=min_rating,
        min_sold=min_sold, brand=brand, attributes=attributes,
        in_stock=in_stock, shop_id=shop_id,
    )
