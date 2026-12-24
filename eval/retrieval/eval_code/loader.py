"""BEIR dataset loader for eval/retrieval/dataset/."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True)
class CorpusDoc:
    doc_id: str
    title: str
    text: str
    root_category: str
    brand_name: str | None


@dataclass(frozen=True)
class QueryItem:
    qid: str
    text: str
    group: str
    root_category: str
    split: str
    intent_note: str


@dataclass(frozen=True)
class BenchmarkDataset:
    corpus: dict[str, CorpusDoc]
    queries: list[QueryItem]
    qrels: dict[str, dict[str, int]]
    split: str


def load_beir_dataset(
    dataset_dir: Path,
    split: Literal["dev", "test", "all"] = "test",
) -> BenchmarkDataset:
    """Load corpus.jsonl, queries.jsonl, and qrels/{dev,test}.tsv."""
    corpus: dict[str, CorpusDoc] = {}
    for line in (dataset_dir / "corpus.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        meta = raw.get("metadata") or {}
        corpus[raw["_id"]] = CorpusDoc(
            doc_id=raw["_id"],
            title=raw["title"],
            text=raw["text"],
            root_category=str(meta.get("root_category", "")),
            brand_name=meta.get("brand_name"),
        )

    queries: list[QueryItem] = []
    for line in (dataset_dir / "queries.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if split != "all" and raw["split"] != split:
            continue
        queries.append(
            QueryItem(
                qid=raw["_id"],
                text=raw["text"],
                group=raw["group"],
                root_category=raw["root_category"],
                split=raw["split"],
                intent_note=raw.get("intent_note", ""),
            )
        )

    qrels: dict[str, dict[str, int]] = {}
    splits_to_read = ("dev", "test") if split == "all" else (split,)
    for sp in splits_to_read:
        tsv_path = dataset_dir / "qrels" / f"{sp}.tsv"
        lines = tsv_path.read_text(encoding="utf-8").splitlines()
        for row in lines[1:]:
            if not row.strip():
                continue
            qid, doc_id, score = row.split("\t")
            qrels.setdefault(qid, {})[doc_id] = int(score)

    return BenchmarkDataset(corpus=corpus, queries=queries, qrels=qrels, split=split)
