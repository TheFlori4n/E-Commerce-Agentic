"""Standard Information Retrieval evaluation metrics and statistical significance tests."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence


def dcg_at_k(relevances: Sequence[int], k: int) -> float:
    total = 0.0
    for idx, rel in enumerate(relevances[:k], start=1):
        if rel > 0:
            total += ((2**rel) - 1) / math.log2(idx + 1)
    return total


def ndcg_at_k(ranked_ids: Sequence[str], qrels: dict[str, int], k: int) -> float:
    ideal_rels = sorted((score for score in qrels.values() if score > 0), reverse=True)
    idcg = dcg_at_k(ideal_rels, k)
    if idcg == 0.0:
        return 0.0
    actual_rels = [qrels.get(doc_id, 0) for doc_id in ranked_ids[:k]]
    return dcg_at_k(actual_rels, k) / idcg


def mrr_at_k(ranked_ids: Sequence[str], qrels: dict[str, int], k: int, *, min_grade: int = 3) -> float:
    for idx, doc_id in enumerate(ranked_ids[:k], start=1):
        if qrels.get(doc_id, 0) >= min_grade:
            return 1.0 / idx
    return 0.0


def recall_at_k(
    ranked_ids: Sequence[str],
    qrels: dict[str, int],
    k: int,
    *,
    min_grade: int = 3,
    capped: bool = False,
) -> float:
    relevant = {doc_id for doc_id, score in qrels.items() if score >= min_grade}
    if not relevant:
        return 0.0
    hits = sum(1 for doc_id in ranked_ids[:k] if doc_id in relevant)
    denom = min(k, len(relevant)) if capped else len(relevant)
    return hits / denom


def precision_at_k(ranked_ids: Sequence[str], qrels: dict[str, int], k: int, *, min_grade: int = 3) -> float:
    if k <= 0:
        return 0.0
    hits = sum(1 for doc_id in ranked_ids[:k] if qrels.get(doc_id, 0) >= min_grade)
    return hits / k


def hit_at_k(ranked_ids: Sequence[str], qrels: dict[str, int], k: int, *, min_grade: int = 3) -> float:
    return 1.0 if any(qrels.get(doc_id, 0) >= min_grade for doc_id in ranked_ids[:k]) else 0.0


def percentile(values: Sequence[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100.0) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def summarize_latencies(latencies_ms: Sequence[float]) -> dict[str, float]:
    if not latencies_ms:
        return {"mean_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0, "min_ms": 0.0, "max_ms": 0.0}
    return {
        "mean_ms": round(sum(latencies_ms) / len(latencies_ms), 2),
        "p50_ms": round(percentile(latencies_ms, 50), 2),
        "p95_ms": round(percentile(latencies_ms, 95), 2),
        "p99_ms": round(percentile(latencies_ms, 99), 2),
        "min_ms": round(min(latencies_ms), 2),
        "max_ms": round(max(latencies_ms), 2),
    }


def paired_bootstrap_test(
    scores_candidate: Sequence[float],
    scores_baseline: Sequence[float],
    *,
    n_resamples: int = 10_000,
    seed: int = 42,
) -> dict[str, float]:
    """Two-sided paired bootstrap significance test with 95% confidence interval for delta."""
    n = len(scores_candidate)
    if n != len(scores_baseline) or n == 0:
        raise ValueError("Paired score sequences must be non-empty and equal length")
    diffs = [c - b for c, b in zip(scores_candidate, scores_baseline, strict=True)]
    observed = sum(diffs) / n
    if all(abs(d) < 1e-12 for d in diffs):
        return {"delta": 0.0, "ci95_low": 0.0, "ci95_high": 0.0, "p_value": 1.0}

    rng = random.Random(seed)
    boot_means: list[float] = []
    centered = [d - observed for d in diffs]
    extreme = 0
    abs_obs = abs(observed)
    for _ in range(n_resamples):
        idxs = [rng.randrange(n) for _ in range(n)]
        boot_means.append(sum(diffs[i] for i in idxs) / n)
        null_mean = sum(centered[i] for i in idxs) / n
        if abs(null_mean) >= abs_obs - 1e-12:
            extreme += 1

    return {
        "delta": round(observed, 4),
        "ci95_low": round(percentile(boot_means, 2.5), 4),
        "ci95_high": round(percentile(boot_means, 97.5), 4),
        "p_value": round((extreme + 1) / (n_resamples + 1), 6),
    }


def wilcoxon_signed_rank_pvalue(
    scores_candidate: Sequence[float],
    scores_baseline: Sequence[float],
) -> float:
    """Two-sided normal-approximation Wilcoxon signed-rank p-value (handles ties)."""
    diffs = [c - b for c, b in zip(scores_candidate, scores_baseline, strict=True) if abs(c - b) > 1e-12]
    n = len(diffs)
    if n == 0:
        return 1.0
    indexed = sorted(enumerate(diffs), key=lambda pair: abs(pair[1]))
    ranks = [0.0] * n
    tie_correction = 0.0
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(abs(indexed[j + 1][1]) - abs(indexed[i][1])) <= 1e-12:
            j += 1
        avg_rank = (i + j + 2) / 2.0
        for pos in range(i, j + 1):
            ranks[indexed[pos][0]] = avg_rank
        t = j - i + 1
        if t > 1:
            tie_correction += t * (t * t - 1)
        i = j + 1

    w_plus = sum(ranks[idx] for idx, d in enumerate(diffs) if d > 0)
    mean_w = n * (n + 1) / 4.0
    var_w = (n * (n + 1) * (2 * n + 1) - tie_correction / 2.0) / 24.0
    if var_w <= 0.0:
        return 1.0
    z = (abs(w_plus - mean_w) - 0.5) / math.sqrt(var_w)
    z = max(0.0, z)
    return round(math.erfc(z / math.sqrt(2.0)), 6)
