"""CLI runner evaluating current retrieval baselines against eval/retrieval/dataset/."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from loader import BenchmarkDataset, load_beir_dataset
from metrics import hit_at_k, mrr_at_k, ndcg_at_k, precision_at_k, recall_at_k
from reporting import aggregate_mode_results, compute_pairwise_significance, save_reports
from retrievers import HttpBackendRetriever, Retriever

logger = logging.getLogger("retrieval-eval")

DEFAULT_DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"
DEFAULT_RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def evaluate_retriever(
    retriever: Retriever,
    dataset: BenchmarkDataset,
    *,
    top_k: int = 20,
    warm_pass: bool = True,
    condensed: bool = False,
) -> dict[str, Any]:
    corpus_ids = set(dataset.corpus.keys())
    fetch_k = min(100, max(top_k * 3, 60)) if condensed else top_k
    cold_responses = []
    for idx, q in enumerate(dataset.queries, start=1):
        resp = retriever.retrieve(q.text, top_k=fetch_k)
        cold_responses.append((q, resp))
        if idx % 50 == 0 or idx == len(dataset.queries):
            logger.info("[%s] cold pass %d/%d", retriever.name, idx, len(dataset.queries))

    warm_latencies: dict[str, float] = {}
    if warm_pass:
        for idx, (q, _) in enumerate(cold_responses, start=1):
            warm_latencies[q.qid] = retriever.retrieve(q.text, top_k=fetch_k).latency_ms
            if idx % 100 == 0 or idx == len(cold_responses):
                logger.info("[%s] warm pass %d/%d", retriever.name, idx, len(cold_responses))

    records: list[dict[str, Any]] = []
    for q, resp in cold_responses:
        qrel = dataset.qrels.get(q.qid, {})
        raw_pairs = list(zip(resp.ranked_ids, resp.ranked_titles, strict=False))
        out_of_corpus = sum(1 for pid, _ in raw_pairs[:top_k] if pid not in corpus_ids)
        if condensed:
            filtered_pairs = [(pid, title) for pid, title in raw_pairs if pid in corpus_ids][:top_k]
            ranked = [pid for pid, _ in filtered_pairs]
            titles = [title for _, title in filtered_pairs]
        else:
            ranked = resp.ranked_ids[:top_k]
            titles = resp.ranked_titles[:top_k]
        records.append(
            {
                "qid": q.qid,
                "group": q.group,
                "root_category": q.root_category,
                "query": q.text,
                "total_returned": resp.total_returned,
                "cold_latency_ms": round(resp.latency_ms, 2),
                "warm_latency_ms": round(warm_latencies.get(q.qid, resp.latency_ms), 2),
                "out_of_corpus_top20": out_of_corpus,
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
                    for pid, title in zip(ranked[:5], titles[:5], strict=False)
                ],
            }
        )
    return aggregate_mode_results(retriever.name, records)


def _fetch_live_catalog_total(base_url: str, timeout: float) -> int | None:
    try:
        resp = httpx.get(f"{base_url.rstrip('/')}/products", params={"page": 1, "page_size": 1}, timeout=timeout)
        resp.raise_for_status()
        return int(resp.json().get("total", 0))
    except httpx.HTTPError:
        return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate NAOH retrieval baselines on BEIR dataset.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--split", choices=("dev", "test", "all"), default="test")
    parser.add_argument("--modes", nargs="+", default=["keyword", "bm25", "hybrid"])
    parser.add_argument("--backend-url", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--no-warm-pass", action="store_true", help="Skip second warm-cache latency pass")
    parser.add_argument(
        "--condensed",
        action="store_true",
        help="Sakai condensed evaluation: filter ranked hits to judged corpus_ids only",
    )
    parser.add_argument("--prefix", default=None, help="Output file prefix (default: baseline_<split>)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    dataset = load_beir_dataset(args.dataset_dir, split=args.split)
    logger.info("Loaded split=%s: %d products, %d queries", args.split, len(dataset.corpus), len(dataset.queries))

    live_total = _fetch_live_catalog_total(args.backend_url, args.timeout)
    modes_results: dict[str, dict[str, Any]] = {}

    with httpx.Client(base_url=args.backend_url.rstrip("/"), timeout=args.timeout) as client:
        for mode in args.modes:
            retriever = HttpBackendRetriever(args.backend_url, mode, client=client)
            modes_results[mode] = evaluate_retriever(
                retriever,
                dataset,
                top_k=args.top_k,
                warm_pass=not args.no_warm_pass,
                condensed=args.condensed,
            )
            m = modes_results[mode]["metrics"]
            wl = modes_results[mode]["warm_latency"]
            logger.info(
                "Mode=%s -> NDCG@5=%.4f NDCG@10=%.4f MRR@10=%.4f Recall@20=%.4f WarmP50=%.1fms",
                mode, m["ndcg@5"], m["ndcg@10"], m["mrr@10"], m["recall@20"], wl["p50_ms"],
            )

    report = {
        "meta": {
            "timestamp_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "backend_url": args.backend_url,
            "dataset_dir": str(args.dataset_dir),
            "split": args.split,
            "corpus_size": len(dataset.corpus),
            "live_catalog_total": live_total,
            "query_count": len(dataset.queries),
            "top_k": args.top_k,
            "warm_pass": not args.no_warm_pass,
            "condensed": args.condensed,
        },
        "modes": modes_results,
        "significance": compute_pairwise_significance(modes_results),
    }
    prefix = args.prefix or f"baseline_{args.split}"
    json_path, md_path = save_reports(report, args.output_dir, prefix)
    logger.info("Saved reports: %s and %s", json_path, md_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
