"""Vietnamese e-commerce query normalizer: acronyms, unit compaction, and catalog spell correction."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_UNIT_RE = re.compile(r"(\d+)\s*(gb|tb|ml|mah|mm|cm|w|l|m2)\b", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")

VN_ECOM_ACRONYMS: dict[str, str] = {
    "kcn": "kem chống nắng",
    "srm": "sữa rửa mặt",
    "ntt": "nước tẩy trang",
    "tdc": "tẩy tế bào chết",
    "ip": "iphone",
    "somi": "sơ mi",
    "tnghe": "tai nghe",
    "dt": "điện thoại",
    "nckd": "nồi chiên không dầu",
    "bgn": "bình giữ nhiệt",
    "ergonomic": "công thái học",
    "sticky": "ghi chú sticky",
}


def fold_vn(text: str) -> str:
    """Fold Vietnamese diacritics (including đ/Đ -> d) into lowercase ASCII tokens."""
    nfc = unicodedata.normalize("NFC", text or "").lower().replace("đ", "d")
    stripped = "".join(
        ch for ch in unicodedata.normalize("NFD", nfc) if unicodedata.category(ch) != "Mn"
    )
    return " ".join(_TOKEN_RE.findall(stripped))


def _damerau_levenshtein(a: str, b: str, max_dist: int = 2) -> int:
    if abs(len(a) - len(b)) > max_dist:
        return max_dist + 1
    la, lb = len(a), len(b)
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j
    for i in range(1, la + 1):
        row_min = max_dist + 1
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            val = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                val = min(val, dp[i - 2][j - 2] + 1)
            dp[i][j] = val
            row_min = min(row_min, val)
        if row_min > max_dist:
            return max_dist + 1
    return dp[la][lb]


class CatalogQueryNormalizer:
    """Normalizes queries using general VN e-commerce acronyms + length-bucketed catalog spell correction."""

    def __init__(self, titles: list[str], brands: list[str]) -> None:
        self._brand_vocab: set[str] = set()
        self._brand_phrases: dict[str, str] = {}
        self._vocab_freq: Counter[str] = Counter()

        for brand in brands:
            if not brand:
                continue
            folded = fold_vn(brand)
            if folded:
                compact = folded.replace(" ", "")
                if len(compact) >= 5 and " " in folded:
                    self._brand_phrases[compact] = brand.lower()
                for tok in folded.split():
                    if len(tok) >= 3:
                        self._brand_vocab.add(tok)
                        self._vocab_freq[tok] += 25

        for title in titles:
            for tok in fold_vn(title).split():
                if len(tok) >= 2:
                    self._vocab_freq[tok] += 1

        self._by_len: dict[int, list[tuple[str, int, bool]]] = defaultdict(list)
        for tok, freq in self._vocab_freq.items():
            if (tok in self._brand_vocab or freq >= 2) and len(tok) >= 4 and not tok.isdigit():
                self._by_len[len(tok)].append((tok, freq, tok in self._brand_vocab))
        self._canonical_cache: dict[str, str] = {}

    def _correct_token(self, token: str) -> str:
        low = token.lower()
        if low in VN_ECOM_ACRONYMS:
            return VN_ECOM_ACRONYMS[low]
        folded = fold_vn(low)
        if not folded or " " in folded:
            return token
        if folded in self._brand_phrases:
            return self._brand_phrases[folded]
        if folded in self._vocab_freq:
            return token
        flen = len(folded)
        if flen < 4 or any(ch.isdigit() for ch in folded):
            return token
        cached = self._canonical_cache.get(folded)
        if cached is not None:
            return cached

        for compact, phrase in self._brand_phrases.items():
            if flen >= 6 and (
                compact.startswith(folded) or _damerau_levenshtein(folded, compact, 1) <= 1
            ):
                self._canonical_cache[folded] = phrase
                return phrase

        max_d = 1 if flen <= 7 else 2
        best_tok: str | None = None
        best_score = (-999, -1, -1)
        f0 = folded[0]
        for cand_len in range(max(4, flen - max_d), flen + max_d + 1):
            for cand, freq, is_brand in self._by_len.get(cand_len, ()):
                if flen <= 5 and cand[0] != f0:
                    continue
                dist = _damerau_levenshtein(folded, cand, max_d)
                if dist <= max_d:
                    score = (-dist, 1 if is_brand else 0, freq)
                    if score > best_score:
                        best_score = score
                        best_tok = cand
        result = best_tok if best_tok is not None else token
        self._canonical_cache[folded] = result
        return result

    def normalize(self, query: str) -> str:
        q = _WS_RE.sub(" ", (query or "").strip())
        if not q:
            return ""
        q = _UNIT_RE.sub(r"\1\2", q)
        out = [self._correct_token(tok) for tok in q.split(" ")]
        return _WS_RE.sub(" ", " ".join(out)).strip()
