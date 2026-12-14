"""Controlled in-process baselines (B1-B5) and lightweight improvements (P1-P3) over cached real embeddings."""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from enhanced_bm25f import EnhancedBM25FIndex, EnhancedDoc
from fusion_and_ltr import (
    DocMetaFeatures,
    FusionConfig,
    LightweightLTRRanker,
    build_doc_feature_cache,
    extract_candidate_features,
    fuse_scores,
    rrf_fuse,
)
from query_normalizer import CatalogQueryNormalizer
from retrievers import RetrievalResponse

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "ecom-backend"))

from app.modules.catalog.bm25_search import BM25FDocument, BM25FIndex


@dataclass
class VectorStore:
    doc_ids: list[str]
    matrix: np.ndarray  # L2-normalized (N, D)
    query_vecs: dict[str, np.ndarray]

    def search(self, query_text: str, *, limit: int = 60, min_sim: float = 0.20) -> list[tuple[str, float]]:
        qvec = self.query_vecs.get(query_text)
        if qvec is None:
            return []
        sims = self.matrix @ qvec
        top_n = min(limit, len(self.doc_ids))
        top_idx = np.argpartition(sims, -top_n)[-top_n:]
        top_idx = top_idx[np.argsort(sims[top_idx])[::-1]]
        return [(self.doc_ids[int(i)], float(sims[i])) for i in top_idx if float(sims[i]) >= min_sim]


def load_vector_store(corpus_ids: list[str], cache_dir: Path) -> VectorStore:
    prod_raw = json.loads((cache_dir / "product_embeddings.json").read_text(encoding="utf-8"))["vectors"]
    mat = np.asarray([prod_raw[pid] for pid in corpus_ids], dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    mat = mat / norms

    q_raw = json.loads((cache_dir / "query_embeddings.json").read_text(encoding="utf-8"))["vectors"]
    q_vecs: dict[str, np.ndarray] = {}
    for q_txt, vec in q_raw.items():
        arr = np.asarray(vec, dtype=np.float32)
        n = float(np.linalg.norm(arr))
        q_vecs[q_txt] = arr / n if n > 0 else arr
    return VectorStore(doc_ids=corpus_ids, matrix=mat, query_vecs=q_vecs)


class AblationEngine:
    """Holds all shared read-only indexes (BM25F v2.1, Enhanced BM25F, VectorStore, Normalizer)."""

    def __init__(self, dataset_dir: Path) -> None:
        raw_corpus = [json.loads(l) for l in (dataset_dir / "corpus.jsonl").read_text(encoding="utf-8").splitlines()]
        self.raw_docs: dict[str, dict[str, Any]] = {d["_id"]: d for d in raw_corpus}
        self.corpus_ids = [d["_id"] for d in raw_corpus]
        self.titles = {d["_id"]: d["title"] for d in raw_corpus}

        self._ilike_rows: list[tuple[str, str]] = [
            (
                d["_id"],
                " ".join([
                    d["title"],
                    str(d["metadata"].get("description") or ""),
                    str(d["metadata"].get("brand_name") or ""),
                    str(d["metadata"].get("category_name") or ""),
                ]).lower(),
            )
            for d in raw_corpus
        ]

        self.bm25_v2 = BM25FIndex([
            BM25FDocument(
                product_id=d["_id"],  # type: ignore[arg-type]
                name=d["title"],
                brand=str(d["metadata"].get("brand_name") or ""),
                category=str(d["metadata"].get("category_name") or ""),
                description=str(d["metadata"].get("description") or ""),
            )
            for d in raw_corpus
        ])

        self.bm25_enhanced = EnhancedBM25FIndex([
            EnhancedDoc(
                doc_id=d["_id"],
                name=d["title"],
                brand=str(d["metadata"].get("brand_name") or ""),
                category=str(d["metadata"].get("category_name") or ""),
                attributes=" ".join(f"{k} {v}" for k, v in (d["metadata"].get("attributes") or {}).items()),
                description=str(d["metadata"].get("description") or ""),
            )
            for d in raw_corpus
        ])

        self.normalizer = CatalogQueryNormalizer(
            titles=[d["title"] for d in raw_corpus],
            brands=[str(d["metadata"].get("brand_name") or "") for d in raw_corpus],
        )
        self.vectors = load_vector_store(self.corpus_ids, dataset_dir / "embeddings_cache")
        self.doc_cache: dict[str, DocMetaFeatures] = build_doc_feature_cache(self.raw_docs)
        self.known_brands = {dm.folded_brand for dm in self.doc_cache.values() if len(dm.folded_brand) >= 3}

    def _wrap(self, ranked_ids: list[str], total: int, elapsed_ms: float, top_k: int) -> RetrievalResponse:
        sliced = ranked_ids[:top_k]
        return RetrievalResponse(
            ranked_ids=sliced,
            ranked_titles=[self.titles.get(pid, "") for pid in sliced],
            total_returned=total,
            latency_ms=elapsed_ms,
        )

    def run_keyword(self, query: str, *, top_k: int = 20) -> RetrievalResponse:
        t0 = time.perf_counter()
        toks = [t.lower() for t in query.strip().split() if t][:8]
        matched = [pid for pid, blob in self._ilike_rows if all(t in blob for t in toks)] if toks else []
        return self._wrap(matched, len(matched), (time.perf_counter() - t0) * 1000.0, top_k)

    def run_bm25(self, query: str, *, top_k: int = 20) -> RetrievalResponse:
        t0 = time.perf_counter()
        ranked = [str(pid) for pid, _ in self.bm25_v2.search(query, limit=max(50, top_k))]
        return self._wrap(ranked, len(ranked), (time.perf_counter() - t0) * 1000.0, top_k)

    def run_dense(self, query: str, *, top_k: int = 20, min_sim: float = 0.20) -> RetrievalResponse:
        t0 = time.perf_counter()
        ranked = [pid for pid, _ in self.vectors.search(query, limit=max(50, top_k), min_sim=min_sim)]
        return self._wrap(ranked, len(ranked), (time.perf_counter() - t0) * 1000.0, top_k)

    def run_hybrid_rrf(self, query: str, *, top_k: int = 20, adaptive: bool = True, enhanced: bool = False) -> RetrievalResponse:
        t0 = time.perf_counter()
        eff_q = self.normalizer.normalize(query) if enhanced else query
        lex = (
            self.bm25_enhanced.search_scores(eff_q, limit=50)
            if enhanced
            else [(str(pid), sc) for pid, sc in self.bm25_v2.search(eff_q, limit=50)]
        )
        vec = self.vectors.search(eff_q, limit=50, min_sim=0.20)
        if not adaptive:
            w_lex, w_vec = 1.0, 1.0
        elif eff_q.isascii():
            w_lex, w_vec = 1.40, 0.90
        elif len(eff_q.split()) <= 2:
            w_lex, w_vec = 1.35, 1.00
        else:
            w_lex, w_vec = 1.00, 1.25
        scores = rrf_fuse(lex, vec, w_lex=w_lex, w_vec=w_vec, k=60.0)
        ranked = [pid for pid, _ in sorted(scores.items(), key=lambda p: p[1], reverse=True)]
        return self._wrap(ranked, len(ranked), (time.perf_counter() - t0) * 1000.0, top_k)

    def stage1_enhanced(self, query: str, fusion_cfg: FusionConfig, *, pool_size: int = 60) -> tuple[str, list[tuple[str, float]], list[tuple[str, float]], dict[str, float]]:
        eff_q = self.normalizer.normalize(query)
        lex = self.bm25_enhanced.search_scores(eff_q, limit=pool_size)
        vec = self.vectors.search(eff_q, limit=pool_size, min_sim=0.15)
        fused = fuse_scores(eff_q, lex, vec, fusion_cfg)
        return eff_q, lex, vec, fused

    def run_p2_fusion(self, query: str, fusion_cfg: FusionConfig, *, top_k: int = 20) -> RetrievalResponse:
        t0 = time.perf_counter()
        _, _, _, fused = self.stage1_enhanced(query, fusion_cfg)
        ranked = [pid for pid, _ in sorted(fused.items(), key=lambda p: p[1], reverse=True)]
        return self._wrap(ranked, len(ranked), (time.perf_counter() - t0) * 1000.0, top_k)

    def run_p3_ltr(
        self,
        query: str,
        fusion_cfg: FusionConfig,
        ranker: LightweightLTRRanker,
        *,
        top_k: int = 20,
        rerank_pool: int = 50,
    ) -> RetrievalResponse:
        t0 = time.perf_counter()
        eff_q, lex, vec, fused = self.stage1_enhanced(query, fusion_cfg)
        candidates = [pid for pid, _ in sorted(fused.items(), key=lambda p: p[1], reverse=True)[:rerank_pool]]
        if not candidates:
            return self._wrap([], 0, (time.perf_counter() - t0) * 1000.0, top_k)
        feats = extract_candidate_features(eff_q, candidates, lex, vec, fused, self.doc_cache, self.known_brands)
        preds = ranker.predict(feats)
        order = np.argsort(preds)[::-1]
        ranked = [candidates[int(i)] for i in order]
        return self._wrap(ranked, len(fused), (time.perf_counter() - t0) * 1000.0, top_k)
