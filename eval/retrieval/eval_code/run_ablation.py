"""Full controlled ablation benchmark (B1-B5 + P1-P3): tune strictly on dev, evaluate once on test."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
from ablation_retrievers import AblationEngine
from fusion_and_ltr import FusionConfig, LightweightLTRRanker, extract_candidate_features
from loader import BenchmarkDataset, QueryItem, load_beir_dataset
from metrics import hit_at_k, mrr_at_k, ndcg_at_k, precision_at_k, recall_at_k
from reporting import aggregate_mode_results, compute_pairwise_significance, save_reports
from retrievers import RetrievalResponse

logger = logging.getLogger("ablation-eval")
DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def _eval_fn(
    mode_name: str,
    fn: Callable[[str], RetrievalResponse],
    dataset: BenchmarkDataset,
    *,
    warmup_runs: int = 1,
    timed_runs: int = 3,
) -> dict[str, Any]:
    for _ in range(warmup_runs):
        for q in dataset.queries[:10]:
            fn(q.text)

    records: list[dict[str, Any]] = []
    for q in dataset.queries:
        times: list[float] = []
        resp = fn(q.text)
        times.append(resp.latency_ms)
        for _ in range(timed_runs - 1):
            times.append(fn(q.text).latency_ms)
        median_ms = sorted(times)[len(times) // 2]
        qrel = dataset.qrels.get(q.qid, {})
        ranked = resp.ranked_ids
        records.append({
            "qid": q.qid,
            "group": q.group,
            "root_category": q.root_category,
            "query": q.text,
            "total_returned": resp.total_returned,
            "cold_latency_ms": round(times[0], 3),
            "warm_latency_ms": round(median_ms, 3),
            "out_of_corpus_top20": 0,
            "ndcg@5": round(ndcg_at_k(ranked, qrel, 5), 6),
            "ndcg@10": round(ndcg_at_k(ranked, qrel, 10), 6),
            "mrr@10": round(mrr_at_k(ranked, qrel, 10, min_grade=3), 6),
            "mrr_any@10": round(mrr_at_k(ranked, qrel, 10, min_grade=1), 6),
            "recall@20": round(recall_at_k(ranked, qrel, 20, min_grade=3, capped=False), 6),
            "recall_capped@20": round(recall_at_k(ranked, qrel, 20, min_grade=3, capped=True), 6),
            "precision@5": round(precision_at_k(ranked, qrel, 5, min_grade=3), 6),
            "hit@5": round(hit_at_k(ranked, qrel, 5, min_grade=3), 6),
            "zero_result": 1.0 if not ranked else 0.0,
            "exact_qrel_count": sum(1 for sc in qrel.values() if sc >= 3),
            "top5": [
                {"id": pid, "title": title, "grade": qrel.get(pid, 0)}
                for pid, title in zip(ranked[:5], resp.ranked_titles[:5], strict=False)
            ],
        })
    return aggregate_mode_results(mode_name, records)


def _tune_fusion_on_dev(engine: AblationEngine, dev: BenchmarkDataset) -> FusionConfig:
    """Grid-search fusion hyperparameters strictly on dev (70 queries) to maximize NDCG@10."""
    from fusion_and_ltr import fuse_scores

    precomputed = [
        (
            q,
            eff_q := engine.normalizer.normalize(q.text),
            engine.bm25_enhanced.search_scores(eff_q, limit=60),
            engine.vectors.search(eff_q, limit=60, min_sim=0.15),
        )
        for q in dev.queries
    ]
    best_cfg, best_ndcg = FusionConfig(), -1.0
    for method in ("dbsf", "convex"):
        for a_ascii in (0.15, 0.25, 0.35):
            for a_short in (0.20, 0.32, 0.45):
                for a_long in (0.55, 0.68, 0.78):
                    for min_cos in (0.25, 0.32, 0.38):
                        for bonus in (0.04, 0.10):
                            cfg = FusionConfig(method, a_ascii, a_short, a_long, min_cos, 60.0, bonus)
                            mean_ndcg = sum(
                                ndcg_at_k(
                                    [p for p, _ in sorted(fuse_scores(eq, lx, vc, cfg).items(), key=lambda x: x[1], reverse=True)[:10]],
                                    dev.qrels.get(q.qid, {}),
                                    10,
                                )
                                for q, eq, lx, vc in precomputed
                            ) / len(precomputed)
                            if mean_ndcg > best_ndcg:
                                best_ndcg, best_cfg = mean_ndcg, cfg
    logger.info("Best P2 Fusion on dev (NDCG@10=%.4f): %s", best_ndcg, best_cfg)
    return best_cfg


def _build_ltr_matrix(
    engine: AblationEngine,
    queries: list[QueryItem],
    qrels: dict[str, dict[str, int]],
    cfg: FusionConfig,
    rerank_pool: int = 50,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[tuple[QueryItem, list[str], np.ndarray]]]:
    xs, ys, ws = [], [], []
    per_query = []
    for q in queries:
        eff_q, lex, vec, fused = engine.stage1_enhanced(q.text, cfg)
        cands = [pid for pid, _ in sorted(fused.items(), key=lambda p: p[1], reverse=True)[:rerank_pool]]
        if not cands:
            per_query.append((q, [], np.empty((0, 16), dtype=np.float32)))
            continue
        feats = extract_candidate_features(eff_q, cands, lex, vec, fused, engine.doc_cache, engine.known_brands)
        qrel = qrels.get(q.qid, {})
        # ESCI exponential gain target aligned with NDCG (0, 1, 3, 7)
        gains = np.asarray([(2 ** qrel.get(pid, 0)) - 1 for pid in cands], dtype=np.float32)
        weights = np.asarray([1.0 / np.log2(rank + 2) for rank in range(len(cands))], dtype=np.float32)
        xs.append(feats)
        ys.append(gains)
        ws.append(weights)
        per_query.append((q, cands, feats))
    return np.vstack(xs), np.concatenate(ys), np.concatenate(ws), per_query


def _select_and_fit_ltr_on_dev(
    engine: AblationEngine,
    dev: BenchmarkDataset,
    cfg: FusionConfig,
) -> tuple[LightweightLTRRanker, dict[str, float]]:
    """5-fold CV strictly on dev to choose Ridge vs HistGBDT without overfitting."""
    cv_results: dict[str, float] = {}
    n_folds = 5
    for kind in ("ridge", "gbdt"):
        fold_ndcgs: list[float] = []
        for fold in range(n_folds):
            tr_q = [q for i, q in enumerate(dev.queries) if i % n_folds != fold]
            va_q = [q for i, q in enumerate(dev.queries) if i % n_folds == fold]
            x_tr, y_tr, w_tr, _ = _build_ltr_matrix(engine, tr_q, dev.qrels, cfg)
            _, _, _, va_items = _build_ltr_matrix(engine, va_q, dev.qrels, cfg)
            model = LightweightLTRRanker(kind=kind)
            model.fit(x_tr, y_tr, sample_weight=w_tr)
            for q, cands, feats in va_items:
                if not cands:
                    fold_ndcgs.append(0.0)
                    continue
                preds = model.predict(feats)
                ranked = [cands[int(i)] for i in np.argsort(preds)[::-1][:10]]
                fold_ndcgs.append(ndcg_at_k(ranked, dev.qrels.get(q.qid, {}), 10))
        cv_results[kind] = round(sum(fold_ndcgs) / len(fold_ndcgs), 4)
        logger.info("Dev 5-fold CV LTR kind=%s -> NDCG@10=%.4f", kind, cv_results[kind])

    best_kind = max(cv_results, key=cv_results.__getitem__)
    x_all, y_all, w_all, _ = _build_ltr_matrix(engine, dev.queries, dev.qrels, cfg)
    final_model = LightweightLTRRanker(kind=best_kind)
    final_model.fit(x_all, y_all, sample_weight=w_all)
    return final_model, cv_results


def _run_split(
    engine: AblationEngine,
    dataset: BenchmarkDataset,
    best_fusion: FusionConfig,
    ltr_model: LightweightLTRRanker,
    extra_meta: dict[str, Any],
) -> dict[str, Any]:
    methods: list[tuple[str, Callable[[str], RetrievalResponse]]] = [
        ("B1_keyword", lambda q: engine.run_keyword(q, top_k=20)),
        ("B2_bm25f", lambda q: engine.run_bm25(q, top_k=20)),
        ("B3_dense_vector", lambda q: engine.run_dense(q, top_k=20)),
        ("B4_hybrid_rrf_1_1", lambda q: engine.run_hybrid_rrf(q, top_k=20, adaptive=False, enhanced=False)),
        ("B5_hybrid_adaptive_rrf", lambda q: engine.run_hybrid_rrf(q, top_k=20, adaptive=True, enhanced=False)),
        ("P1_norm_attr_bm25f_rrf", lambda q: engine.run_hybrid_rrf(q, top_k=20, adaptive=True, enhanced=True)),
        ("P2_dbsf_convex", lambda q: engine.run_p2_fusion(q, best_fusion, top_k=20)),
        ("P3_lightweight_ltr", lambda q: engine.run_p3_ltr(q, best_fusion, ltr_model, top_k=20)),
    ]
    modes: dict[str, dict[str, Any]] = {}
    for name, fn in methods:
        modes[name] = _eval_fn(name, fn, dataset)
        m = modes[name]["metrics"]
        wl = modes[name]["warm_latency"]
        logger.info(
            "[%s | %s] NDCG@5=%.4f NDCG@10=%.4f MRR@10=%.4f R@20=%.4f P50=%.2fms P95=%.2fms",
            dataset.split, name, m["ndcg@5"], m["ndcg@10"], m["mrr@10"], m["recall@20"], wl["p50_ms"], wl["p95_ms"],
        )

    return {
        "meta": {
            "timestamp_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "backend_url": "in-process (cached openrouter/qwen/qwen3-embedding-8b)",
            "dataset_dir": str(DATASET_DIR),
            "split": dataset.split,
            "corpus_size": len(dataset.corpus),
            "live_catalog_total": len(dataset.corpus),
            "query_count": len(dataset.queries),
            "top_k": 20,
            "warm_pass": True,
            **extra_meta,
        },
        "modes": modes,
        "significance": compute_pairwise_significance(modes),
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    engine = AblationEngine(DATASET_DIR)
    dev = load_beir_dataset(DATASET_DIR, split="dev")
    test = load_beir_dataset(DATASET_DIR, split="test")

    best_fusion = _tune_fusion_on_dev(engine, dev)
    ltr_model, cv_scores = _select_and_fit_ltr_on_dev(engine, dev, best_fusion)
    meta = {
        "tuned_fusion_config": best_fusion.__dict__,
        "ltr_dev_5fold_cv_ndcg10": cv_scores,
        "selected_ltr_kind": ltr_model.kind,
    }

    dev_report = _run_split(engine, dev, best_fusion, ltr_model, meta)
    save_reports(dev_report, RESULTS_DIR, "ablation_dev")

    test_report = _run_split(engine, test, best_fusion, ltr_model, meta)
    save_reports(test_report, RESULTS_DIR, "ablation_test")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
