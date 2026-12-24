"""Structured JSON and Markdown report generation for retrieval evaluation."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from metrics import paired_bootstrap_test, summarize_latencies, wilcoxon_signed_rank_pvalue


def aggregate_mode_results(
    mode_name: str,
    query_records: list[dict[str, Any]],
) -> dict[str, Any]:
    count = len(query_records)
    metric_keys = (
        "ndcg@5",
        "ndcg@10",
        "mrr@10",
        "mrr_any@10",
        "recall@20",
        "recall_capped@20",
        "precision@5",
        "hit@5",
        "zero_result",
    )
    overall = {
        key: round(sum(rec[key] for rec in query_records) / count, 4) if count else 0.0
        for key in metric_keys
    }
    by_group_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in query_records:
        by_group_rows[rec["group"]].append(rec)

    by_group: dict[str, dict[str, Any]] = {}
    for group, rows in sorted(by_group_rows.items()):
        g_cnt = len(rows)
        by_group[group] = {
            "count": g_cnt,
            **{key: round(sum(r[key] for r in rows) / g_cnt, 4) for key in metric_keys},
            "warm_p50_ms": summarize_latencies([r["warm_latency_ms"] for r in rows])["p50_ms"],
        }

    out_of_corpus_total = sum(rec["out_of_corpus_top20"] for rec in query_records)
    return {
        "mode": mode_name,
        "query_count": count,
        "metrics": overall,
        "cold_latency": summarize_latencies([r["cold_latency_ms"] for r in query_records]),
        "warm_latency": summarize_latencies([r["warm_latency_ms"] for r in query_records]),
        "out_of_corpus_top20_total": out_of_corpus_total,
        "by_group": by_group,
        "queries": query_records,
    }


def compute_pairwise_significance(modes_data: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    mode_names = list(modes_data.keys())
    comparisons: list[dict[str, Any]] = []
    for i in range(len(mode_names)):
        for j in range(i + 1, len(mode_names)):
            base_name, cand_name = mode_names[i], mode_names[j]
            base_scores = [q["ndcg@10"] for q in modes_data[base_name]["queries"]]
            cand_scores = [q["ndcg@10"] for q in modes_data[cand_name]["queries"]]
            boot = paired_bootstrap_test(cand_scores, base_scores)
            wilcoxon_p = wilcoxon_signed_rank_pvalue(cand_scores, base_scores)
            comparisons.append(
                {
                    "candidate": cand_name,
                    "baseline": base_name,
                    "metric": "ndcg@10",
                    **boot,
                    "wilcoxon_p_value": wilcoxon_p,
                    "significant_p05": bool(boot["p_value"] < 0.05 and wilcoxon_p < 0.05),
                }
            )
    return comparisons


def render_markdown_report(report: dict[str, Any]) -> str:
    meta = report["meta"]
    modes = report["modes"]
    mode_names = list(modes.keys())
    lines = [
        f"# Báo cáo Đánh giá Baseline Retrieval — `{meta['split']}` ({meta['query_count']} truy vấn)",
        "",
        f"- **Thời điểm chạy (UTC):** `{meta['timestamp_utc']}`",
        f"- **Backend URL:** `{meta['backend_url']}`",
        f"- **Dataset:** `{meta['dataset_dir']}` (`{meta['corpus_size']}` sản phẩm trong `corpus.jsonl`, live DB total: `{meta['live_catalog_total']}`)",
        f"- **Top-K đánh giá:** `{meta['top_k']}` | **Warm pass:** `{meta['warm_pass']}`",
        "",
        "## 1. Bảng tổng hợp các phương pháp Baseline",
        "",
        "| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name in mode_names:
        m = modes[name]["metrics"]
        wl = modes[name]["warm_latency"]
        cl = modes[name]["cold_latency"]
        lines.append(
            f"| `{name}` | `{m['ndcg@5']:.4f}` | **`{m['ndcg@10']:.4f}`** | `{m['mrr@10']:.4f}` | "
            f"`{m['recall@20']:.4f}` | `{m['recall_capped@20']:.4f}` | `{m['precision@5']:.4f}` | "
            f"`{m['zero_result'] * 100:.1f}%` | `{wl['p50_ms']:.1f}` | `{wl['p95_ms']:.1f}` | `{cl['p50_ms']:.1f}` |"
        )

    lines.extend(["", "## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn", ""])
    header = "| Nhóm truy vấn | Số câu | " + " | ".join(f"`{n}` (NDCG@10 / R@20)" for n in mode_names) + " |"
    sep = "| :--- | :---: | " + " | ".join(":---:" for _ in mode_names) + " |"
    lines.extend([header, sep])
    groups = sorted(modes[mode_names[0]]["by_group"].keys())
    for grp in groups:
        cnt = modes[mode_names[0]]["by_group"][grp]["count"]
        cells = [
            f"`{modes[n]['by_group'][grp]['ndcg@10']:.4f}` / `{modes[n]['by_group'][grp]['recall@20']:.4f}`"
            for n in mode_names
        ]
        lines.append(f"| `{grp}` | {cnt} | " + " | ".join(cells) + " |")

    if report.get("significance"):
        lines.extend([
            "",
            "## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`",
            "",
            "| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
        ])
        for row in report["significance"]:
            sig = "Có" if row["significant_p05"] else "Không"
            lines.append(
                f"| `{row['candidate']}` vs `{row['baseline']}` | `{row['delta']:+.4f}` | "
                f"`[{row['ci95_low']:+.4f}, {row['ci95_high']:+.4f}]` | `{row['p_value']:.6f}` | "
                f"`{row['wilcoxon_p_value']:.6f}` | **{sig}** |"
            )

    focus_mode = "hybrid" if "hybrid" in modes else mode_names[-1]
    worst = sorted(modes[focus_mode]["queries"], key=lambda q: (q["ndcg@10"], q["recall@20"]))[:12]
    lines.extend([
        "",
        f"## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `{focus_mode}`",
        "",
        "| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :--- |",
    ])
    for q in worst:
        top1 = q["top5"][0]["title"][:55] if q["top5"] else "(0 kết quả)"
        lines.append(
            f"| `{q['qid']}` | `{q['group']}` | {q['query']} | `{q['ndcg@10']:.4f}` | "
            f"`{q['mrr@10']:.4f}` | `{q['recall@20']:.4f}` | {top1} |"
        )
    return "\n".join(lines) + "\n"


def save_reports(report: dict[str, Any], output_dir: Path, prefix: str) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"{prefix}.json"
    md_path = output_dir / f"{prefix}.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown_report(report), encoding="utf-8")
    return json_path, md_path
