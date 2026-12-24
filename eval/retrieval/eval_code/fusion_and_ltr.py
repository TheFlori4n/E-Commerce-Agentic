"""Score fusion (RRF, DBSF, Adaptive Convex) and Lightweight CPU LTR (<2ms/query)."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

import numpy as np
from enhanced_bm25f import norm_folded
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

_NUM_UNIT_RE = re.compile(r"\b\d+(?:\.\d+)?(?:gb|tb|ml|mah|mm|cm|w|l|m2|inch|hz|5g|4k|spf\d+)\b", re.IGNORECASE)


def rrf_fuse(
    lex_ranked: list[tuple[str, float]],
    vec_ranked: list[tuple[str, float]],
    *,
    w_lex: float = 1.0,
    w_vec: float = 1.0,
    k: float = 60.0,
) -> dict[str, float]:
    scores: dict[str, float] = {}
    for rank, (doc_id, _) in enumerate(lex_ranked, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + w_lex / (k + rank)
    for rank, (doc_id, _) in enumerate(vec_ranked, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + w_vec / (k + rank)
    return scores


def _dbsf_normalize(ranked: list[tuple[str, float]], z_clip: float = 3.0) -> dict[str, float]:
    """Qdrant-style Distribution-Based Score Fusion normalization into [0, 1]."""
    if not ranked:
        return {}
    vals = [s for _, s in ranked]
    if len(vals) == 1:
        return {ranked[0][0]: 1.0}
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    std = math.sqrt(var)
    if std < 1e-9:
        return {doc_id: 1.0 for doc_id, _ in ranked}
    lo, hi = mean - z_clip * std, mean + z_clip * std
    span = hi - lo
    return {doc_id: max(0.0, min(1.0, (s - lo) / span)) for doc_id, s in ranked}


def _minmax_normalize(ranked: list[tuple[str, float]]) -> dict[str, float]:
    if not ranked:
        return {}
    vals = [s for _, s in ranked]
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9:
        return {doc_id: 1.0 for doc_id, _ in ranked}
    return {doc_id: (s - lo) / (hi - lo) for doc_id, s in ranked}


@dataclass(frozen=True)
class FusionConfig:
    method: str = "dbsf"  # "dbsf" | "convex" | "rrf"
    alpha_ascii: float = 0.25
    alpha_short: float = 0.30
    alpha_long: float = 0.62
    min_cosine: float = 0.30
    rrf_k: float = 60.0
    both_branch_bonus: float = 0.08


def select_alpha(query: str, cfg: FusionConfig) -> float:
    if query.isascii():
        return cfg.alpha_ascii
    return cfg.alpha_short if len(query.split()) <= 2 else cfg.alpha_long


def fuse_scores(
    query: str,
    lex_ranked: list[tuple[str, float]],
    vec_ranked: list[tuple[str, float]],
    cfg: FusionConfig,
) -> dict[str, float]:
    filtered_vec = [(doc_id, sim) for doc_id, sim in vec_ranked if sim >= cfg.min_cosine]
    if cfg.method == "rrf":
        alpha = select_alpha(query, cfg)
        return rrf_fuse(lex_ranked, filtered_vec, w_lex=1.0 - alpha, w_vec=alpha, k=cfg.rrf_k)

    norm_fn = _dbsf_normalize if cfg.method == "dbsf" else _minmax_normalize
    lex_norm = norm_fn(lex_ranked)
    vec_norm = norm_fn(filtered_vec)
    alpha = select_alpha(query, cfg)

    all_ids = set(lex_norm.keys()) | set(vec_norm.keys())
    fused: dict[str, float] = {}
    for doc_id in all_ids:
        in_lex = doc_id in lex_norm
        in_vec = doc_id in vec_norm
        score = (1.0 - alpha) * lex_norm.get(doc_id, 0.0) + alpha * vec_norm.get(doc_id, 0.0)
        if in_lex and in_vec:
            score += cfg.both_branch_bonus
        fused[doc_id] = score
    return fused


@dataclass(frozen=True)
class DocMetaFeatures:
    folded_name: str
    name_tokens: frozenset[str]
    name_head_tokens: frozenset[str]
    name_bigrams: frozenset[str]
    folded_brand: str
    folded_category: str
    folded_text: str
    spec_tokens: frozenset[str]


def build_doc_feature_cache(corpus_docs: dict[str, dict[str, Any]]) -> dict[str, DocMetaFeatures]:
    cache: dict[str, DocMetaFeatures] = {}
    for doc_id, doc in corpus_docs.items():
        meta = doc["metadata"]
        fname = norm_folded(doc["title"])
        ntoks = fname.split()
        bigrams = frozenset(f"{ntoks[i]}_{ntoks[i + 1]}" for i in range(len(ntoks) - 1))
        full_folded = norm_folded(doc["text"])
        specs = frozenset(m.lower() for m in _NUM_UNIT_RE.findall(full_folded))
        cache[doc_id] = DocMetaFeatures(
            folded_name=fname,
            name_tokens=frozenset(ntoks),
            name_head_tokens=frozenset(ntoks[:4]),
            name_bigrams=bigrams,
            folded_brand=norm_folded(str(meta.get("brand_name") or "")),
            folded_category=norm_folded(str(meta.get("category_name") or "")),
            folded_text=full_folded,
            spec_tokens=specs,
        )
    return cache


def extract_candidate_features(
    query: str,
    candidate_ids: list[str],
    lex_ranked: list[tuple[str, float]],
    vec_ranked: list[tuple[str, float]],
    dbsf_scores: dict[str, float],
    doc_cache: dict[str, DocMetaFeatures],
    known_brands: set[str],
) -> np.ndarray:
    """Build 16-dim numerical feature matrix for lightweight CPU LTR (<1ms per query)."""
    lex_raw = dict(lex_ranked)
    vec_raw = dict(vec_ranked)
    lex_rank = {d: i for i, (d, _) in enumerate(lex_ranked, start=1)}
    vec_rank = {d: i for i, (d, _) in enumerate(vec_ranked, start=1)}
    lex_dbsf = _dbsf_normalize(lex_ranked)
    vec_dbsf = _dbsf_normalize(vec_ranked)
    lex_max = max(lex_raw.values()) if lex_raw else 1.0
    vec_max = max(vec_raw.values()) if vec_raw else 1.0

    q_fo = norm_folded(query)
    q_toks = q_fo.split()
    q_tok_set = set(q_toks)
    q_head = set(q_toks[:2])
    q_bigrams = {f"{q_toks[i]}_{q_toks[i + 1]}" for i in range(len(q_toks) - 1)}
    q_specs = {m.lower() for m in _NUM_UNIT_RE.findall(q_fo)}
    mentioned_brands = {b for b in known_brands if re.search(rf"\b{re.escape(b)}\b", q_fo)}
    is_ascii = 1.0 if query.isascii() else 0.0
    q_len = float(len(q_toks))

    rows: list[list[float]] = []
    for doc_id in candidate_ids:
        dm = doc_cache[doc_id]
        l_score = lex_raw.get(doc_id, 0.0)
        v_score = vec_raw.get(doc_id, 0.0)
        l_rr = 1.0 / (20.0 + lex_rank[doc_id]) if doc_id in lex_rank else 0.0
        v_rr = 1.0 / (20.0 + vec_rank[doc_id]) if doc_id in vec_rank else 0.0
        name_cov = len(q_tok_set & dm.name_tokens) / max(len(q_tok_set), 1)
        head_cov = len(q_head & dm.name_head_tokens) / max(len(q_head), 1)
        bigram_cov = len(q_bigrams & dm.name_bigrams) / max(len(q_bigrams), 1) if q_bigrams else 0.0
        phrase_in_name = 1.0 if (len(q_toks) >= 2 and q_fo in dm.folded_name) else 0.0
        brand_match = 1.0 if (mentioned_brands and dm.folded_brand in mentioned_brands) else 0.0
        brand_mismatch = 1.0 if (mentioned_brands and dm.folded_brand not in mentioned_brands) else 0.0
        spec_cov = len(q_specs & dm.spec_tokens) / len(q_specs) if q_specs else 0.0
        in_both = 1.0 if (doc_id in lex_raw and doc_id in vec_raw) else 0.0

        rows.append([
            l_score / max(lex_max, 1e-6),
            v_score,
            v_score / max(vec_max, 1e-6),
            lex_dbsf.get(doc_id, 0.0),
            vec_dbsf.get(doc_id, 0.0),
            dbsf_scores.get(doc_id, 0.0),
            l_rr,
            v_rr,
            in_both,
            name_cov,
            head_cov,
            bigram_cov,
            phrase_in_name,
            brand_match - brand_mismatch,
            spec_cov,
            is_ascii * l_rr + (1.0 - is_ascii) * (q_len >= 4) * v_rr,
        ])
    return np.asarray(rows, dtype=np.float32)


class LightweightLTRRanker:
    """Fast CPU Learning-to-Rank model (Linear Ridge or Histogram GBDT, <2ms/query)."""

    def __init__(self, kind: str = "gbdt") -> None:
        self.kind = kind
        if kind == "ridge":
            self._model: Any = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        else:
            self._model = HistGradientBoostingRegressor(
                max_iter=80,
                max_depth=3,
                learning_rate=0.05,
                min_samples_leaf=25,
                l2_regularization=5.0,
                random_state=42,
            )

    def fit(self, x: np.ndarray, y: np.ndarray, sample_weight: np.ndarray | None = None) -> None:
        if sample_weight is not None and self.kind != "ridge":
            self._model.fit(x, y, sample_weight=sample_weight)
        else:
            self._model.fit(x, y)

    def predict(self, x: np.ndarray) -> np.ndarray:
        return np.asarray(self._model.predict(x), dtype=np.float64)
