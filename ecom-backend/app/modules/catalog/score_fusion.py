"""Query-Adaptive Distribution-Based Score Fusion (DBSF) for hybrid catalog retrieval (P2)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class FusionConfig:
    """Dev-tuned Query-Adaptive DBSF hyperparameters (verified on 280-query VN benchmark)."""

    alpha_ascii: float = 0.25
    alpha_short: float = 0.20
    alpha_long: float = 0.78
    min_cosine: float = 0.38
    fallback_min_cosine: float = 0.20
    both_branch_bonus: float = 0.10
    z_clip: float = 3.0


DEFAULT_P2_FUSION_CONFIG = FusionConfig()


def select_vector_alpha(query: str, cfg: FusionConfig = DEFAULT_P2_FUSION_CONFIG) -> float:
    """Select dense vector mixing weight alpha based on Vietnamese script and query length."""
    if query.isascii():
        return cfg.alpha_ascii
    return cfg.alpha_short if len(query.split()) <= 2 else cfg.alpha_long


def dbsf_normalize(
    ranked: list[tuple[UUID, float]],
    *,
    z_clip: float = 3.0,
) -> dict[UUID, float]:
    """Normalize raw branch scores into [0, 1] via 3-sigma distribution bounds (Qdrant DBSF)."""
    if not ranked:
        return {}
    if len(ranked) == 1:
        return {ranked[0][0]: 1.0}
    vals = [score for _, score in ranked]
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    std = math.sqrt(var)
    if std < 1e-9:
        return {pid: 1.0 for pid, _ in ranked}
    lo = mean - z_clip * std
    hi = mean + z_clip * std
    span = hi - lo
    return {pid: max(0.0, min(1.0, (score - lo) / span)) for pid, score in ranked}


def fuse_hybrid_dbsf(
    query: str,
    lex_ranked: list[tuple[UUID, float]],
    vec_ranked: list[tuple[UUID, float]],
    *,
    cfg: FusionConfig = DEFAULT_P2_FUSION_CONFIG,
) -> dict[UUID, float]:
    """Fuse BM25F and pgvector cosine candidates using Query-Adaptive DBSF + agreement bonus."""
    filtered_vec = [(pid, sim) for pid, sim in vec_ranked if sim >= cfg.min_cosine]
    if not filtered_vec and not lex_ranked:
        filtered_vec = [(pid, sim) for pid, sim in vec_ranked if sim >= cfg.fallback_min_cosine]

    lex_norm = dbsf_normalize(lex_ranked, z_clip=cfg.z_clip)
    vec_norm = dbsf_normalize(filtered_vec, z_clip=cfg.z_clip)
    alpha = select_vector_alpha(query, cfg)

    all_ids = set(lex_norm.keys()) | set(vec_norm.keys())
    fused: dict[UUID, float] = {}
    for pid in all_ids:
        in_lex = pid in lex_norm
        in_vec = pid in vec_norm
        score = (1.0 - alpha) * lex_norm.get(pid, 0.0) + alpha * vec_norm.get(pid, 0.0)
        if in_lex and in_vec:
            score += cfg.both_branch_bonus
        fused[pid] = score
    return fused
