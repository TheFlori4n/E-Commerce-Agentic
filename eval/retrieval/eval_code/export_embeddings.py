"""Export real 1536-dim product embeddings from PostgreSQL and cache query embeddings."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from query_normalizer import CatalogQueryNormalizer
from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "ecom-backend"))

from app.core.config import get_settings
from app.modules.catalog.embedding_client import EmbeddingClient

DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"
CACHE_DIR = DATASET_DIR / "embeddings_cache"

logger = logging.getLogger("export-embeddings")


def _load_root_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def _parse_pgvector(raw: object) -> list[float]:
    if isinstance(raw, (list, tuple)):
        return [float(x) for x in raw]
    s = str(raw).strip().lstrip("[").rstrip("]")
    return [float(x) for x in s.split(",") if x]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    root_env = _load_root_env(REPO_ROOT / ".env")
    settings = get_settings()
    emb_base = root_env.get("EMBEDDING_API_BASE") or settings.EMBEDDING_API_BASE
    emb_key = root_env.get("EMBEDDING_API_KEY") or settings.EMBEDDING_API_KEY.get_secret_value()
    emb_model = root_env.get("EMBEDDING_MODEL") or settings.EMBEDDING_MODEL
    emb_dim = int(root_env.get("EMBEDDING_DIMENSIONS") or settings.EMBEDDING_DIMENSIONS)
    db_url = (root_env.get("DATABASE_URL") or settings.DATABASE_URL).replace("@postgres:", "@127.0.0.1:")

    corpus = [json.loads(line) for line in (DATASET_DIR / "corpus.jsonl").read_text(encoding="utf-8").splitlines()]
    corpus_ids = [doc["_id"] for doc in corpus]
    corpus_id_set = set(corpus_ids)

    prod_out = CACHE_DIR / "product_embeddings.json"
    prod_vecs: dict[str, list[float]] = {}
    if prod_out.exists():
        prod_vecs = json.loads(prod_out.read_text(encoding="utf-8")).get("vectors", {})

    if len(prod_vecs) < len(corpus_ids):
        engine = create_engine(db_url, connect_args={"connect_timeout": 10})
        with engine.connect() as conn:
            rows = conn.execute(text("SELECT product_id::text, embedding::text FROM product_embeddings")).all()
            for pid, vec_text in rows:
                if pid in corpus_id_set:
                    prod_vecs[pid] = _parse_pgvector(vec_text)
        prod_out.write_text(json.dumps({"model": emb_model, "vectors": prod_vecs}), encoding="utf-8")
    logger.info("Product vectors ready: %d/%d", len(prod_vecs), len(corpus_ids))

    normalizer = CatalogQueryNormalizer(
        titles=[d["title"] for d in corpus],
        brands=[str(d["metadata"].get("brand_name") or "") for d in corpus],
    )
    queries = [json.loads(line) for line in (DATASET_DIR / "queries.jsonl").read_text(encoding="utf-8").splitlines()]
    unique_texts: list[str] = []
    seen: set[str] = set()
    changed_count = 0
    for q in queries:
        norm = normalizer.normalize(q["text"])
        if norm != q["text"]:
            changed_count += 1
        for txt in (q["text"], norm):
            if txt not in seen:
                seen.add(txt)
                unique_texts.append(txt)
    logger.info("Query normalizer modified %d/%d queries -> %d unique strings", changed_count, len(queries), len(unique_texts))

    q_out = CACHE_DIR / "query_embeddings.json"
    existing_q: dict[str, list[float]] = {}
    if q_out.exists():
        existing_q = json.loads(q_out.read_text(encoding="utf-8")).get("vectors", {})

    embedder = EmbeddingClient(
        base_url=emb_base,
        api_key=emb_key,
        model=emb_model,
        dimensions=emb_dim,
        timeout=60.0,
    )
    to_embed = [t for t in unique_texts if t not in existing_q]
    logger.info("Embedding %d/%d unique query strings with model=%s", len(to_embed), len(unique_texts), emb_model)
    for i in range(0, len(to_embed), 32):
        chunk = to_embed[i : i + 32]
        vecs = embedder.embed_texts(chunk)
        for txt, vec in zip(chunk, vecs, strict=True):
            existing_q[txt] = vec
        logger.info("Embedded %d/%d query strings", min(i + 32, len(to_embed)), len(to_embed))

    q_out.write_text(json.dumps({"model": emb_model, "vectors": existing_q}, ensure_ascii=False), encoding="utf-8")
    logger.info("Saved %d query vectors -> %s", len(existing_q), q_out)


if __name__ == "__main__":
    main()
