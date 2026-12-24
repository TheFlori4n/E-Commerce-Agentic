"""5-field Vietnamese BM25F with attribute indexing, inverted trigram fuzzy index, and brand awareness (P2)."""

from __future__ import annotations

import math
import re
import threading
import unicodedata
from collections import Counter
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Brand, Category, Product, ProductVariant
from app.modules.catalog.query_normalizer import CatalogQueryNormalizer
from app.modules.sellers.seller_models import Shop

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_BM25_K1 = 1.2
_FIELD_WEIGHTS: dict[str, float] = {
    "name": 3.4,
    "brand": 2.4,
    "category": 1.4,
    "attributes": 1.6,
    "description": 0.9,
}
_FIELD_B: dict[str, float] = {
    "name": 0.75,
    "brand": 0.45,
    "category": 0.50,
    "attributes": 0.50,
    "description": 0.75,
}
_FOLDED_DISCOUNT = 0.88
_FUZZY_DISCOUNT = 0.65
_FUZZY_MIN_TERM_LEN = 4
_FUZZY_MIN_SIMILARITY = 0.50
_MIN_RELATIVE_SCORE = 0.18


def normalize_vn_exact(text: str) -> str:
    """Unicode NFC + lowercase + collapsed whitespace, preserving Vietnamese diacritics."""
    return " ".join(_TOKEN_RE.findall(unicodedata.normalize("NFC", text or "").lower()))


def fold_vn_accents(text: str) -> str:
    """Fold Vietnamese diacritics (including đ/Đ -> d) into lowercase ASCII tokens."""
    nfc = unicodedata.normalize("NFC", text or "").lower().replace("đ", "d")
    stripped = "".join(
        ch for ch in unicodedata.normalize("NFD", nfc) if unicodedata.category(ch) != "Mn"
    )
    return " ".join(_TOKEN_RE.findall(stripped))


def _bigrams(tokens: list[str]) -> frozenset[str]:
    return frozenset(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))


def _char_trigrams(token: str) -> frozenset[str]:
    padded = f"^{token}$"
    if len(padded) < 3:
        return frozenset({padded})
    return frozenset(padded[i : i + 3] for i in range(len(padded) - 2))


@dataclass(frozen=True)
class BM25FDocument:
    """Structured public product representation for 5-field BM25F indexing."""

    product_id: UUID
    name: str
    brand: str = ""
    category: str = ""
    description: str = ""
    attributes: str = ""


class BM25FIndex:
    """Immutable in-memory 5-field BM25F index with inverted trigram fuzzy lookup & query normalizer."""

    def __init__(self, documents: list[BM25FDocument]) -> None:
        self._doc_count = len(documents)
        self._doc_ids = [d.product_id for d in documents]
        self._folded_names = [fold_vn_accents(d.name) for d in documents]
        self._folded_brands = [fold_vn_accents(d.brand) for d in documents]
        self._folded_categories = [fold_vn_accents(d.category) for d in documents]
        self._name_bigrams = [_bigrams(fn.split()) for fn in self._folded_names]
        self._name_head_tokens = [frozenset(fn.split()[:4]) for fn in self._folded_names]
        self._normalizer = CatalogQueryNormalizer(
            [d.name for d in documents], [d.brand for d in documents]
        )

        known_brands = {b for b in self._folded_brands if len(b) >= 3}
        self._single_brands = {b for b in known_brands if " " not in b}
        self._multi_brands = tuple(sorted(b for b in known_brands if " " in b))
        self._exact_postings: dict[str, tuple[float, list[tuple[int, float]]]] = {}
        self._folded_postings: dict[str, tuple[float, list[tuple[int, float]]]] = {}
        self._tri_post: dict[str, list[str]] = {}
        self._term_tri_len: dict[str, int] = {}
        self._fuzzy_cache: dict[str, list[tuple[float, str]]] = {}

        if not documents:
            return

        fields = tuple(_FIELD_WEIGHTS.keys())
        exact_toks: list[dict[str, list[str]]] = []
        folded_toks: list[dict[str, list[str]]] = []
        tot_ex = {f: 0 for f in fields}
        tot_fo = {f: 0 for f in fields}
        for doc in documents:
            raw = {
                "name": doc.name,
                "brand": doc.brand,
                "category": doc.category,
                "attributes": doc.attributes,
                "description": doc.description[:1200],
            }
            et = {f: normalize_vn_exact(raw[f]).split() for f in fields}
            ft = {f: fold_vn_accents(raw[f]).split() for f in fields}
            for f in fields:
                tot_ex[f] += len(et[f])
                tot_fo[f] += len(ft[f])
            exact_toks.append(et)
            folded_toks.append(ft)

        avg_ex = {f: max(1.0, tot_ex[f] / self._doc_count) for f in fields}
        avg_fo = {f: max(1.0, tot_fo[f] / self._doc_count) for f in fields}
        self._build_postings(exact_toks, avg_ex, self._exact_postings)
        self._build_postings(folded_toks, avg_fo, self._folded_postings)

        for term in self._folded_postings:
            if len(term) >= _FUZZY_MIN_TERM_LEN:
                tris = _char_trigrams(term)
                self._term_tri_len[term] = len(tris)
                for tri in tris:
                    self._tri_post.setdefault(tri, []).append(term)

    def normalize_query(self, query: str) -> str:
        return self._normalizer.normalize(query)

    def _build_postings(
        self,
        tokens_by_doc: list[dict[str, list[str]]],
        avgdl: dict[str, float],
        target: dict[str, tuple[float, list[tuple[int, float]]]],
    ) -> None:
        raw_post: dict[str, list[tuple[int, float]]] = {}
        for doc_idx, field_map in enumerate(tokens_by_doc):
            pseudo_tf: dict[str, float] = {}
            for fname, weight in _FIELD_WEIGHTS.items():
                tokens = field_map[fname]
                if not tokens:
                    continue
                b = _FIELD_B[fname]
                scale = weight / max((1.0 - b) + b * (len(tokens) / avgdl[fname]), 1e-6)
                for term, count in Counter(tokens).items():
                    pseudo_tf[term] = pseudo_tf.get(term, 0.0) + count * scale
            for term, tf_val in pseudo_tf.items():
                raw_post.setdefault(term, []).append((doc_idx, tf_val))

        k1_plus_1 = _BM25_K1 + 1.0
        for term, plist in raw_post.items():
            idf = math.log(1.0 + (self._doc_count - len(plist) + 0.5) / (len(plist) + 0.5))
            precomputed = [
                (doc_idx, idf * ((tf_val * k1_plus_1) / (tf_val + _BM25_K1)))
                for doc_idx, tf_val in plist
            ]
            target[term] = (idf, precomputed)

    def _fuzzy_expand(self, term: str) -> list[tuple[float, str]]:
        cached = self._fuzzy_cache.get(term)
        if cached is not None:
            return cached
        q_tris = _char_trigrams(term)
        q_len = len(q_tris)
        shared: dict[str, int] = {}
        for tri in q_tris:
            for vocab_term in self._tri_post.get(tri, ()):
                shared[vocab_term] = shared.get(vocab_term, 0) + 1
        matches = [
            ((2.0 * cnt) / (q_len + self._term_tri_len[v_term]), v_term)
            for v_term, cnt in shared.items()
            if (2.0 * cnt) / (q_len + self._term_tri_len[v_term]) >= _FUZZY_MIN_SIMILARITY
        ]
        matches.sort(reverse=True)
        top = matches[:3]
        self._fuzzy_cache[term] = top
        return top

    def _detect_brands(self, folded_q: str, q_tokens: set[str]) -> set[str]:
        found = q_tokens & self._single_brands
        for mb in self._multi_brands:
            if mb in folded_q:
                found.add(mb)
        return found

    def search(self, query: str, *, limit: int = 60, min_rel: float = _MIN_RELATIVE_SCORE) -> list[tuple[UUID, float]]:
        """Return up to `limit` `(product_id, bm25f_score)` pairs sorted descending."""
        if not self._doc_count:
            return []
        exact_terms = normalize_vn_exact(query).split()[:12]
        folded_terms = fold_vn_accents(query).split()[:12]
        if not folded_terms:
            return []

        scores: dict[int, float] = {}
        folded_q = " ".join(folded_terms)
        q_bigrams = _bigrams(folded_terms)
        head_q = set(folded_terms[:2])
        mentioned_brands = self._detect_brands(folded_q, set(folded_terms))

        for idx_t, fo_tok in enumerate(folded_terms):
            ex_tok = exact_terms[idx_t] if idx_t < len(exact_terms) else ""
            doc_contrib: dict[int, float] = {}
            ex_entry = self._exact_postings.get(ex_tok)
            if ex_entry is not None:
                for d_i, val in ex_entry[1]:
                    doc_contrib[d_i] = val
            fo_entry = self._folded_postings.get(fo_tok)
            if fo_entry is not None:
                for d_i, val in fo_entry[1]:
                    s = _FOLDED_DISCOUNT * val
                    if s > doc_contrib.get(d_i, 0.0):
                        doc_contrib[d_i] = s
            elif len(fo_tok) >= _FUZZY_MIN_TERM_LEN:
                for sim, fuzz_term in self._fuzzy_expand(fo_tok):
                    scale = _FUZZY_DISCOUNT * sim
                    for d_i, val in self._folded_postings[fuzz_term][1]:
                        s = scale * val
                        if s > doc_contrib.get(d_i, 0.0):
                            doc_contrib[d_i] = s
            for d_i, s in doc_contrib.items():
                scores[d_i] = scores.get(d_i, 0.0) + s

        if not scores:
            return []

        has_phrase = len(folded_terms) >= 2
        q_bg_len = len(q_bigrams)
        head_len = len(head_q)
        for d_i, base_score in list(scores.items()):
            boost = 1.0
            fname = self._folded_names[d_i]
            if has_phrase and folded_q in fname:
                boost += 0.30
                if fname.startswith(folded_q):
                    boost += 0.30
            if q_bg_len:
                boost += 0.25 * (len(q_bigrams & self._name_bigrams[d_i]) / q_bg_len)
            if head_len:
                matched_head = head_q & self._name_head_tokens[d_i]
                if matched_head:
                    boost += 0.15 * (len(matched_head) / head_len)
            if mentioned_brands:
                if self._folded_brands[d_i] in mentioned_brands:
                    boost += 0.35
                else:
                    boost *= 0.80
            if self._folded_categories[d_i] == folded_q:
                boost += 0.30
            scores[d_i] = base_score * boost

        ranked = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
        cutoff = ranked[0][1] * min_rel
        return [(self._doc_ids[d_i], round(sc, 6)) for d_i, sc in ranked if sc >= cutoff][:limit]


_INDEX_LOCK = threading.Lock()
_CACHED_INDEX_KEY: tuple[int, int, str] | None = None
_CACHED_INDEX: BM25FIndex | None = None


def clear_bm25f_index_cache() -> None:
    """Reset the process-wide BM25F index cache (used on shutdown or tests)."""
    global _CACHED_INDEX_KEY, _CACHED_INDEX
    with _INDEX_LOCK:
        _CACHED_INDEX_KEY = None
        _CACHED_INDEX = None


def _flatten_variant_attributes(db: Session, product_ids: list[UUID]) -> dict[UUID, str]:
    if not product_ids:
        return {}
    rows = db.execute(
        select(ProductVariant.product_id, ProductVariant.attributes).where(
            ProductVariant.is_active.is_(True),
            ProductVariant.product_id.in_(product_ids),
        )
    ).all()
    grouped: dict[UUID, list[str]] = {}
    for pid, attrs in rows:
        if isinstance(attrs, dict):
            parts = [f"{k} {v}" for k, v in attrs.items() if v is not None]
            if parts:
                grouped.setdefault(pid, []).extend(parts)
    return {pid: " ".join(dict.fromkeys(parts)) for pid, parts in grouped.items()}


def _get_or_build_bm25f_index(db: Session) -> BM25FIndex:
    global _CACHED_INDEX_KEY, _CACHED_INDEX
    count_val, max_updated = db.execute(
        select(func.count(Product.id), func.max(Product.updated_at)).where(Product.status == "approved")
    ).one()
    bind_key = id(db.get_bind()) if db.get_bind() is not None else 0
    fingerprint = (bind_key, int(count_val or 0), str(max_updated or ""))

    with _INDEX_LOCK:
        if _CACHED_INDEX is not None and _CACHED_INDEX_KEY == fingerprint:
            return _CACHED_INDEX

    rows = db.execute(
        select(Product.id, Product.name, Product.description, Brand.name, Category.name)
        .join(Category, Category.id == Product.category_id)
        .join(Shop, Shop.id == Product.shop_id)
        .outerjoin(Brand, Brand.id == Product.brand_id)
        .where(
            Product.status == "approved",
            Category.is_active.is_(True),
            Shop.status == "active",
            Shop.is_on_vacation.is_(False),
        )
    ).all()
    attr_map = _flatten_variant_attributes(db, [row[0] for row in rows])
    docs = [
        BM25FDocument(
            product_id=pid,
            name=name or "",
            description=desc or "",
            brand=brand_name or "",
            category=cat_name or "",
            attributes=attr_map.get(pid, ""),
        )
        for pid, name, desc, brand_name, cat_name in rows
    ]
    index = BM25FIndex(docs)
    with _INDEX_LOCK:
        _CACHED_INDEX_KEY = fingerprint
        _CACHED_INDEX = index
    return index


def normalize_catalog_query(db: Session, query: str) -> str:
    """Normalize a raw user search query using the cached catalog normalizer."""
    index = _get_or_build_bm25f_index(db)
    return index.normalize_query(query) or query.strip()


def bm25f_rank_product_ids(
    db: Session,
    query: str,
    *,
    limit: int = 60,
    normalize: bool = True,
) -> list[tuple[UUID, float]]:
    """Rank approved public products using 5-field Vietnamese BM25F + query normalization."""
    index = _get_or_build_bm25f_index(db)
    effective_query = index.normalize_query(query) if normalize else query
    return index.search(effective_query or query, limit=limit)
