"""Small RAG: BM25 retrieval over the FAQ and price list, then a grounded answer.

The list is a few dozen lines, so keyword retrieval is enough and needs no embedding
service. Questions are already translated to English by the detail agent.
"""
import re
from functools import lru_cache

from rank_bm25 import BM25Okapi

from . import config, llm

STOPWORDS = {"a", "an", "the", "is", "are", "do", "does", "you", "i", "my", "of", "to", "for",
             "it", "will", "be", "can", "what", "how", "and", "or", "in", "on", "me", "your"}


def _tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS]


@lru_cache(maxsize=1)
def _index():
    text = (config.ROOT / "data" / "faq.md").read_text(encoding="utf-8")
    chunks = [c.strip() for c in re.split(r"\n(?=## )", text) if c.strip().startswith("## ")]
    return chunks, BM25Okapi([_tokens(c) for c in chunks])


def retrieve(question: str, k: int = 3) -> list[str]:
    chunks, bm25 = _index()
    scores = bm25.get_scores(_tokens(question))
    ranked = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:k]
    return [chunks[i] for i in ranked if scores[i] > 0]


def answer(question: str) -> dict:
    context = retrieve(question)
    if not context:
        return {"answerable": False, "answer": "", "context": []}
    result = llm.answer_from_context(question, "\n\n".join(context))
    return {"answerable": result.answerable, "answer": result.answer, "context": context}
