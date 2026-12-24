"""Optimized Attribute- & Bigram/Brand-Aware Vietnamese BM25F with inverted trigram index & O(1) brand match."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_BM25_K1 = 1.2
_FIELD_WEIGHTS = {"name": 3.4, "brand": 2.4, "category": 1.4, "attributes": 1.6, "description": 0.9}
_FIELD_B = {"name": 0.75, "brand": 0.45, "category": 0.50, "attributes": 0.50, "description": 0.75}
_FOLDED_DISCOUNT = 0.88
_FUZZY_DISCOUNT = 0.65


def norm_exact(text: str) -> str:
    return " ".join(_TOKEN_RE.findall(unicodedata.normalize("NFC", text or "").lower()))


def norm_folded(text: str) -> str:
    nfc = unicodedata.normalize("NFC", text or "").lower().replace("đ", "d")
    stripped = "".join(ch for ch in unicodedata.normalize("NFD", nfc) if unicodedata.category(ch) != "Mn")
    return " ".join(_TOKEN_RE.findall(stripped))


def _bigrams(tokens: list[str]) -> frozenset[str]:
    return frozenset(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))


def _trigrams(token: str) -> frozenset[str]:
    padded = f"^{token}$"
    return frozenset({padded}) if len(padded) < 3 else frozenset(padded[i : i + 3] for i in range(len(padded) - 2))


@dataclass(frozen=True)
class EnhancedDoc:
    doc_id: str
    name: str
    brand: str
    category: str
    attributes: str
    description: str


class EnhancedBM25FIndex:
    """Fast BM25F over 5 fields with inverted trigram fuzzy index & O(1) brand lookup."""

    def __init__(self, docs: list[EnhancedDoc]) -> None:
        self._n = len(docs)
        self._doc_ids = [d.doc_id for d in docs]
        self._folded_names = [norm_folded(d.name) for d in docs]
        self._folded_brands = [norm_folded(d.brand) for d in docs]
        self._folded_cats = [norm_folded(d.category) for d in docs]
        self._name_bigrams = [_bigrams(fn.split()) for fn in self._folded_names]
        self._name_head_tokens = [frozenset(fn.split()[:4]) for fn in self._folded_names]

        known_brands = {b for b in self._folded_brands if len(b) >= 3}
        self._single_brands = {b for b in known_brands if " " not in b}
        self._multi_brands = tuple(sorted(b for b in known_brands if " " in b))

        fields = tuple(_FIELD_WEIGHTS.keys())
        ex_toks: list[dict[str, list[str]]] = []
        fo_toks: list[dict[str, list[str]]] = []
        tot_ex = {f: 0 for f in fields}
        tot_fo = {f: 0 for f in fields}
        for d in docs:
            raw = {"name": d.name, "brand": d.brand, "category": d.category, "attributes": d.attributes, "description": d.description}
            et = {f: norm_exact(raw[f]).split() for f in fields}
            ft = {f: norm_folded(raw[f]).split() for f in fields}
            for f in fields:
                tot_ex[f] += len(et[f])
                tot_fo[f] += len(ft[f])
            ex_toks.append(et)
            fo_toks.append(ft)

        avg_ex = {f: max(tot_ex[f] / max(self._n, 1), 1.0) for f in fields}
        avg_fo = {f: max(tot_fo[f] / max(self._n, 1), 1.0) for f in fields}
        self._ex_post: dict[str, tuple[float, list[tuple[int, float]]]] = {}
        self._fo_post: dict[str, tuple[float, list[tuple[int, float]]]] = {}
        self._build_postings(ex_toks, avg_ex, self._ex_post)
        self._build_postings(fo_toks, avg_fo, self._fo_post)

        # Inverted trigram index: trigram -> terms sharing that trigram (avoids O(|V|) scan)
        self._tri_post: dict[str, list[str]] = {}
        self._term_tri_len: dict[str, int] = {}
        for term in self._fo_post:
            if len(term) >= 4:
                tris = _trigrams(term)
                self._term_tri_len[term] = len(tris)
                for tri in tris:
                    self._tri_post.setdefault(tri, []).append(term)
        self._fuzzy_cache: dict[str, list[tuple[float, str]]] = {}

    def _build_postings(
        self,
        docs_toks: list[dict[str, list[str]]],
        avg_len: dict[str, float],
        out: dict[str, tuple[float, list[tuple[int, float]]]],
    ) -> None:
        raw_post: dict[str, list[tuple[int, float]]] = {}
        for idx, f_map in enumerate(docs_toks):
            tf_by_term: dict[str, float] = {}
            for f, w in _FIELD_WEIGHTS.items():
                toks = f_map[f]
                if not toks:
                    continue
                norm = 1.0 - _FIELD_B[f] + _FIELD_B[f] * (len(toks) / avg_len[f])
                for term, cnt in Counter(toks).items():
                    tf_by_term[term] = tf_by_term.get(term, 0.0) + w * (cnt / norm)
            for term, wtf in tf_by_term.items():
                raw_post.setdefault(term, []).append((idx, wtf))

        k1_plus_1 = _BM25_K1 + 1.0
        for term, plist in raw_post.items():
            idf = math.log(1.0 + (self._n - len(plist) + 0.5) / (len(plist) + 0.5))
            # Precompute BM25 term contribution per doc to skip floating math at query time
            precomputed = [(d_i, idf * ((wtf * k1_plus_1) / (wtf + _BM25_K1))) for d_i, wtf in plist]
            out[term] = (idf, precomputed)

    def _fuzzy_expand(self, token: str) -> list[tuple[float, str]]:
        cached = self._fuzzy_cache.get(token)
        if cached is not None:
            return cached
        q_tris = _trigrams(token)
        q_len = len(q_tris)
        shared_counts: dict[str, int] = {}
        for tri in q_tris:
            for term in self._tri_post.get(tri, ()):
                shared_counts[term] = shared_counts.get(term, 0) + 1
        cands: list[tuple[float, str]] = []
        for term, shared in shared_counts.items():
            sim = (2.0 * shared) / (q_len + self._term_tri_len[term])
            if sim >= 0.50:
                cands.append((sim, term))
        cands.sort(reverse=True)
        top = cands[:3]
        self._fuzzy_cache[token] = top
        return top

    def _detect_brands(self, q_fo_str: str, q_fo_set: set[str]) -> set[str]:
        found = q_fo_set & self._single_brands
        for mb in self._multi_brands:
            if mb in q_fo_str:
                found.add(mb)
        return found

    def search_scores(self, query: str, *, limit: int = 60, min_rel: float = 0.18) -> list[tuple[str, float]]:
        q_ex_toks = norm_exact(query).split()
        q_fo_toks = norm_folded(query).split()
        if not q_fo_toks:
            return []

        scores: dict[int, float] = {}
        q_fo_str = " ".join(q_fo_toks)
        q_fo_set = set(q_fo_toks)
        q_bigrams = _bigrams(q_fo_toks)
        head_q = set(q_fo_toks[:2])
        mentioned_brands = self._detect_brands(q_fo_str, q_fo_set)

        for idx_t, fo_tok in enumerate(q_fo_toks):
            ex_tok = q_ex_toks[idx_t] if idx_t < len(q_ex_toks) else ""
            doc_contrib: dict[int, float] = {}
            ex_entry = self._ex_post.get(ex_tok)
            if ex_entry is not None:
                for d_i, val in ex_entry[1]:
                    doc_contrib[d_i] = val
            fo_entry = self._fo_post.get(fo_tok)
            if fo_entry is not None:
                for d_i, val in fo_entry[1]:
                    s = _FOLDED_DISCOUNT * val
                    if s > doc_contrib.get(d_i, 0.0):
                        doc_contrib[d_i] = s
            elif len(fo_tok) >= 4:
                for sim, t in self._fuzzy_expand(fo_tok):
                    scale = _FUZZY_DISCOUNT * sim
                    for d_i, val in self._fo_post[t][1]:
                        s = scale * val
                        if s > doc_contrib.get(d_i, 0.0):
                            doc_contrib[d_i] = s
            for d_i, s in doc_contrib.items():
                scores[d_i] = scores.get(d_i, 0.0) + s

        if not scores:
            return []

        has_phrase = len(q_fo_toks) >= 2
        q_bg_len = len(q_bigrams)
        head_len = len(head_q)
        for d_i, base in list(scores.items()):
            boost = 1.0
            fname = self._folded_names[d_i]
            if has_phrase and q_fo_str in fname:
                boost += 0.30
                if fname.startswith(q_fo_str):
                    boost += 0.30
            if q_bg_len:
                boost += 0.25 * (len(q_bigrams & self._name_bigrams[d_i]) / q_bg_len)
            if head_len:
                matched_head = head_q & self._name_head_tokens[d_i]
                if matched_head:
                    boost += 0.15 * (len(matched_head) / head_len)
            if mentioned_brands:
                if self._folded_brands[d_i] in mentioned_brands:
                    boost += 0.35
                else:
                    boost *= 0.80
            if self._folded_cats[d_i] == q_fo_str:
                boost += 0.30
            scores[d_i] = base * boost

        ranked = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
        cutoff = ranked[0][1] * min_rel
        return [(self._doc_ids[d_i], round(sc, 6)) for d_i, sc in ranked if sc >= cutoff][:limit]
