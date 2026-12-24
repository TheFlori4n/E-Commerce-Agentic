"""Unit tests for IR metrics, statistical tests, and BEIR dataset loader."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from loader import load_beir_dataset
from metrics import (
    hit_at_k,
    mrr_at_k,
    ndcg_at_k,
    paired_bootstrap_test,
    precision_at_k,
    recall_at_k,
    summarize_latencies,
    wilcoxon_signed_rank_pvalue,
)


@pytest.mark.unit
def test_ndcg_mrr_recall_precision_hit_exact_values() -> None:
    qrels = {"d1": 3, "d2": 2, "d3": 1, "d4": 3}
    # Ideal order for k=4: [3, 3, 2, 1]
    assert math.isclose(ndcg_at_k(["d1", "d4", "d2", "d3"], qrels, 4), 1.0, rel_tol=1e-9)
    assert math.isclose(ndcg_at_k(["d_bad", "d1"], qrels, 5), (7.0 / math.log2(3)) / (7.0 + 7.0 / math.log2(3) + 3.0 / math.log2(4) + 1.0 / math.log2(5)), rel_tol=1e-9)
    assert ndcg_at_k([], qrels, 5) == 0.0

    assert math.isclose(mrr_at_k(["d2", "d1", "d4"], qrels, 10, min_grade=3), 0.5)
    assert math.isclose(mrr_at_k(["d2", "d1"], qrels, 10, min_grade=1), 1.0)
    assert math.isclose(recall_at_k(["d1", "d2", "d3"], qrels, 20, min_grade=3), 0.5)
    assert math.isclose(recall_at_k(["d1", "d4"], qrels, 1, min_grade=3, capped=True), 1.0)
    assert math.isclose(precision_at_k(["d1", "d2", "d4", "x", "y"], qrels, 5, min_grade=3), 0.4)
    assert hit_at_k(["d2", "d3"], qrels, 5, min_grade=3) == 0.0
    assert hit_at_k(["d2", "d1"], qrels, 5, min_grade=3) == 1.0


@pytest.mark.unit
def test_latency_summary_and_significance_tests() -> None:
    lat = summarize_latencies([10.0, 20.0, 30.0, 40.0, 100.0])
    assert lat["p50_ms"] == 30.0
    assert lat["min_ms"] == 10.0 and lat["max_ms"] == 100.0

    cand = [0.9, 0.85, 0.92, 0.88, 0.95, 0.91, 0.87, 0.93, 0.89, 0.94]
    base = [0.4, 0.45, 0.50, 0.42, 0.55, 0.48, 0.41, 0.49, 0.44, 0.46]
    boot = paired_bootstrap_test(cand, base, n_resamples=2000, seed=7)
    assert boot["delta"] > 0.4
    assert boot["p_value"] < 0.01
    assert wilcoxon_signed_rank_pvalue(cand, base) < 0.01

    same = paired_bootstrap_test(base, base, n_resamples=500, seed=7)
    assert same["delta"] == 0.0 and same["p_value"] == 1.0
    assert wilcoxon_signed_rank_pvalue(base, base) == 1.0


@pytest.mark.unit
def test_load_beir_dataset_splits() -> None:
    dataset_dir = Path(__file__).resolve().parent.parent / "dataset"
    dev = load_beir_dataset(dataset_dir, split="dev")
    test = load_beir_dataset(dataset_dir, split="test")
    assert len(dev.corpus) == 1218
    assert len(dev.queries) == 70
    assert len(test.queries) == 210
    assert set(dev.qrels.keys()) == {q.qid for q in dev.queries}
    assert set(test.qrels.keys()) == {q.qid for q in test.queries}
