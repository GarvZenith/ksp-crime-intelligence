"""Case similarity detection — links related cases across jurisdictions.

Algorithm: TF-IDF over (description + MO tags + crime type) -> cosine similarity.
Custom numpy implementation (no sklearn).

Why TF-IDF over embeddings for the prototype:
  - deterministic, explainable ("matched on: gas-cutter, night-entry")
  - zero model download / GPU; runs anywhere
  - MO tags are short structured tokens — lexical overlap IS the signal
  Production upgrade: sentence embeddings + pgvector for semantic matches.

Input : cases DataFrame, target case_id, top_k
Output: ranked similar cases with score + shared MO terms
Complexity: build O(n·m), query O(n·v). Cached corpus per process.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

_WORD = re.compile(r"[a-z0-9\-]{3,}")
_STOP = {"the", "and", "was", "from", "with", "for", "victim", "accused", "reported",
         "case", "investigation", "value", "area", "near", "rs"}


def _tokens(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOP]


class SimilarityIndex:
    """In-memory TF-IDF index over the case corpus."""

    def __init__(self, cases: pd.DataFrame):
        self.case_ids = cases["id"].to_numpy()
        docs = (cases["crime_type"].fillna("") + " " +
                cases["mo_tags"].fillna("").str.replace(",", " ") + " " +
                cases["description"].fillna("")).tolist()
        tokenized = [_tokens(d) for d in docs]

        vocab: dict[str, int] = {}
        for toks in tokenized:
            for t in set(toks):
                vocab.setdefault(t, len(vocab))
        self.vocab = vocab

        n, v = len(docs), len(vocab)
        tf = np.zeros((n, v), dtype=np.float32)
        for i, toks in enumerate(tokenized):
            for t in toks:
                tf[i, vocab[t]] += 1
        df = (tf > 0).sum(axis=0)
        self.idf = np.log((1 + n) / (1 + df)) + 1
        mat = tf * self.idf
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1
        self.matrix = mat / norms
        self._row_of = {cid: i for i, cid in enumerate(self.case_ids)}
        self._inv_vocab = {i: t for t, i in vocab.items()}

    def similar(self, case_id: int, top_k: int = 10) -> list[dict]:
        row = self._row_of.get(case_id)
        if row is None:
            return []
        scores = self.matrix @ self.matrix[row]
        scores[row] = -1
        top = np.argsort(-scores)[:top_k]
        out = []
        qvec = self.matrix[row]
        for idx in top:
            if scores[idx] <= 0.05:
                continue
            shared = qvec * self.matrix[idx]
            terms = [self._inv_vocab[int(j)] for j in np.argsort(-shared)[:5] if shared[j] > 0]
            out.append({
                "case_id": int(self.case_ids[idx]),
                "score": round(float(scores[idx]), 3),
                "matched_terms": terms,
            })
        return out


_index_cache: dict[int, SimilarityIndex] = {}


def get_index(cases: pd.DataFrame) -> SimilarityIndex:
    """Cache keyed on corpus size — rebuild only when data changes."""
    key = len(cases)
    if key not in _index_cache:
        _index_cache.clear()
        _index_cache[key] = SimilarityIndex(cases)
    return _index_cache[key]
