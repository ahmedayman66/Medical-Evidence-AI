from __future__ import annotations

from collections import Counter
import math
import re
import unicodedata
from typing import Any

TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)
ARABIC_DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")

# Conservative English stopwords — only the highest-frequency function words
# that appeared in DF >= 28/35 in our corpus diagnostic.
ENGLISH_STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "but", "by",
    "for", "from", "had", "has", "have", "he", "her", "his",
    "how", "if", "in", "into", "is", "it", "its",
    "may", "more", "no", "not", "of", "on", "or",
    "should", "so", "such", "than", "that", "the", "their",
    "them", "then", "there", "these", "they", "this", "to",
    "was", "were", "what", "when", "which", "who", "will", "with",
})


def normalize_text(text: str) -> str:
    """Conservative multilingual normalization for BM25."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = ARABIC_DIACRITICS_RE.sub("", text)
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    text = text.replace("ى", "ي")
    return text


def tokenize(text: str) -> list[str]:
    """Tokenize English + Arabic without destroying clinical terms."""
    return TOKEN_RE.findall(normalize_text(text))


def tokenize_v2(
    text: str,
    remove_stopwords: bool = True,
) -> list[str]:
    """
    Improved tokenizer for BM25 V2.

    Changes from V1:
    - Strips trailing punctuation characters stuck to Arabic tokens
    - Removes high-frequency English stopwords
    - Preserves all clinical terms, numbers, and abbreviations
    """
    raw_tokens = TOKEN_RE.findall(normalize_text(text))
    if not remove_stopwords:
        return raw_tokens
    return [t for t in raw_tokens if t not in ENGLISH_STOPWORDS]


class BM25Retriever:
    """Small dependency-free BM25 retriever for the project corpus."""

    def __init__(
        self,
        chunks: list[dict[str, Any]],
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        if not chunks:
            raise ValueError("BM25 corpus cannot be empty.")
        if k1 <= 0:
            raise ValueError("k1 must be > 0")
        if not 0 <= b <= 1:
            raise ValueError("b must be in [0, 1]")

        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.tokenized_corpus = [tokenize(c["text"]) for c in chunks]
        self.doc_lengths = [len(tokens) for tokens in self.tokenized_corpus]
        self.avgdl = sum(self.doc_lengths) / len(self.doc_lengths)

        self.document_frequency: Counter[str] = Counter()
        for tokens in self.tokenized_corpus:
            self.document_frequency.update(set(tokens))

        self.n_docs = len(self.chunks)
        self.idf = {
            term: math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))
            for term, df in self.document_frequency.items()
        }

    def score(self, query: str, doc_index: int) -> float:
        query_terms = tokenize(query)
        if not query_terms:
            return 0.0

        tokens = self.tokenized_corpus[doc_index]
        frequencies = Counter(tokens)
        dl = self.doc_lengths[doc_index]
        norm = 1.0 - self.b + self.b * (dl / self.avgdl)

        score = 0.0
        for term in query_terms:
            tf = frequencies.get(term, 0)
            if tf == 0:
                continue
            idf = self.idf.get(term, 0.0)
            score += idf * ((tf * (self.k1 + 1.0)) / (tf + self.k1 * norm))
        return float(score)

    def search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        if top_k <= 0:
            raise ValueError("top_k must be > 0")

        scored = [
            (idx, self.score(query, idx))
            for idx in range(self.n_docs)
        ]
        scored.sort(key=lambda item: (-item[1], item[0]))

        results: list[dict[str, Any]] = []
        for rank, (idx, score) in enumerate(scored[:top_k], start=1):
            result = dict(self.chunks[idx])
            result["rank"] = rank
            result["bm25_score"] = float(score)
            results.append(result)
        return results


class BM25RetrieverV2:
    """
    BM25 V2 with stopword removal and optional field-aware scoring.

    Key improvements over V1 (based on diagnostic findings):
    1. English stopword removal — prevents high-DF function words from
       dominating scores and inflating supporting/special chunk ranks.
    2. Optional section_title field weighting — allows separate boosting
       of section headings to improve topical precision.

    Note: Arabic queries still score ~0 against this English corpus.
    BM25 is inherently monolingual; cross-lingual retrieval relies on
    the Dense (BGE-M3) component.
    """

    def __init__(
        self,
        chunks: list[dict[str, Any]],
        k1: float = 1.5,
        b: float = 0.75,
        title_weight: float = 0.0,
    ) -> None:
        """
        Args:
            chunks: Corpus chunks with 'text' and optional 'section_title'.
            k1: BM25 term frequency saturation parameter.
            b: BM25 length normalization parameter.
            title_weight: Weight for section_title field score (0.0 = disabled).
        """
        if not chunks:
            raise ValueError("BM25 corpus cannot be empty.")
        if k1 <= 0:
            raise ValueError("k1 must be > 0")
        if not 0 <= b <= 1:
            raise ValueError("b must be in [0, 1]")
        if title_weight < 0:
            raise ValueError("title_weight must be >= 0")

        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.title_weight = title_weight

        # Body index (stopwords removed)
        self.body_tokens = [
            tokenize_v2(c["text"], remove_stopwords=True)
            for c in chunks
        ]
        self.body_lengths = [len(t) for t in self.body_tokens]
        self.body_avgdl = (
            sum(self.body_lengths) / len(self.body_lengths)
            if self.body_lengths
            else 1.0
        )

        self.body_df: Counter[str] = Counter()
        for tokens in self.body_tokens:
            self.body_df.update(set(tokens))

        self.n_docs = len(chunks)
        self.body_idf = {
            term: math.log(
                1.0 + (self.n_docs - df + 0.5) / (df + 0.5)
            )
            for term, df in self.body_df.items()
        }

        # Title index (if field weighting enabled)
        if self.title_weight > 0:
            self.title_tokens = [
                tokenize_v2(
                    c.get("section_title", "") or "",
                    remove_stopwords=True,
                )
                for c in chunks
            ]
            self.title_lengths = [
                len(t) for t in self.title_tokens
            ]
            self.title_avgdl = (
                sum(self.title_lengths) / max(len(self.title_lengths), 1)
                if any(self.title_lengths)
                else 1.0
            )
            self.title_df: Counter[str] = Counter()
            for tokens in self.title_tokens:
                self.title_df.update(set(tokens))
            self.title_idf = {
                term: math.log(
                    1.0 + (self.n_docs - df + 0.5) / (df + 0.5)
                )
                for term, df in self.title_df.items()
            }
        else:
            self.title_tokens = [[] for _ in chunks]
            self.title_lengths = [0] * len(chunks)
            self.title_avgdl = 1.0
            self.title_df = Counter()
            self.title_idf = {}

    def _bm25_field_score(
        self,
        query_terms: list[str],
        doc_tokens: list[str],
        dl: int,
        avgdl: float,
        idf_map: dict[str, float],
    ) -> float:
        """Compute BM25 score for a single field."""
        if not query_terms or not doc_tokens:
            return 0.0
        freq = Counter(doc_tokens)
        norm = 1.0 - self.b + self.b * (dl / avgdl) if avgdl > 0 else 1.0

        total = 0.0
        for term in query_terms:
            tf = freq.get(term, 0)
            if tf == 0:
                continue
            idf = idf_map.get(term, 0.0)
            total += idf * ((tf * (self.k1 + 1.0)) / (tf + self.k1 * norm))
        return total

    def score(self, query: str, doc_index: int) -> float:
        """Score a query against a document, combining body and title fields."""
        query_terms = tokenize_v2(query, remove_stopwords=True)
        if not query_terms:
            return 0.0

        body_score = self._bm25_field_score(
            query_terms,
            self.body_tokens[doc_index],
            self.body_lengths[doc_index],
            self.body_avgdl,
            self.body_idf,
        )

        if self.title_weight > 0:
            title_score = self._bm25_field_score(
                query_terms,
                self.title_tokens[doc_index],
                self.title_lengths[doc_index],
                self.title_avgdl,
                self.title_idf,
            )
            return body_score + self.title_weight * title_score

        return body_score

    def search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        """Search the corpus and return top_k results."""
        if top_k <= 0:
            raise ValueError("top_k must be > 0")

        scored = [
            (idx, self.score(query, idx))
            for idx in range(self.n_docs)
        ]
        scored.sort(key=lambda item: (-item[1], item[0]))

        results: list[dict[str, Any]] = []
        for rank, (idx, s) in enumerate(scored[:top_k], start=1):
            result = dict(self.chunks[idx])
            result["rank"] = rank
            result["bm25_score"] = float(s)
            results.append(result)
        return results