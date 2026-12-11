"""optimized.py: Cost-optimized Brew Buddy with Caching, Order-Query Skip, and TF-IDF RAG."""

import argparse
import json
import re
import time

from baseline import call_llm
from cache import ResponseCache
from config import (
    MODEL_NAME,
    QUESTIONS_PATH,
    RESULTS_OPTIMIZED_PATH,
)
from retrieval import KBRetriever

OPTIMIZED_SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base excerpts below. Preserve all relevant details and conditions from the excerpts, including temperatures, timeframes, quantities, and next steps.
If the answer is not in the excerpts, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE EXCERPTS:
{kb}
"""

ORDER_STATUS_RESPONSE = (
    "Please share your order number and our support team will help you check "
    "your delivery status right away (support@dailybrew.example, Mon–Sat 9 AM–7 PM IST)."
)

OUT_OF_SCOPE_RESPONSE = (
    "I'm not sure about that as it isn't covered in Daily Brew's knowledge base. "
    "If you need help with Daily Brew products or orders, I'd be happy to connect you "
    "with our support team at support@dailybrew.example."
)

# Patterns for personal order-status queries (excludes general shipping policy or damaged items)
_ORDER_STATUS_PATTERNS = [
    r"\bmy order\b.*\b(arrived|where|status|track|delay|late|yet)\b",
    r"\bwhere is (?:my )?order\b",
    r"\btrack(ing)?\b.*\border\b",
    r"\border status\b",
    r"\bstatus\b.*\border\b",
    r"\border\s*(?:#|no\.?|number)?\s*db\d+\b",
    r"\bmera order\b",
    r"\border kab\b",
]
_ORDER_EXCLUDE_PATTERNS = [
    r"\b(leak|leaking|damaged|broken|spoiled|missing|refund|return)\b",
    r"\bhow long do orders\b",
    r"\bfree shipping\b",
]


def is_order_status_query(question: str) -> bool:
    """Return True if the question is a personal order-status check safe to skip LLM."""
    q = question.lower()
    if any(re.search(pat, q) for pat in _ORDER_EXCLUDE_PATTERNS):
        return False
    return any(re.search(pat, q) for pat in _ORDER_STATUS_PATTERNS)


class OptimizedBrewBuddy:
    """Orchestrates Cache -> Order-Status Skip -> TF-IDF Retrieval -> Gemini LLM."""

    def __init__(self, use_cache: bool = True, top_k: int = 3, cache_path=None):
        self.retriever = KBRetriever()
        if use_cache:
            self.cache = ResponseCache(cache_path=cache_path) if cache_path else ResponseCache()
        else:
            self.cache = None
        self.top_k = top_k

    def answer(self, question: str, context_note: str = "") -> dict:
        """Answer a customer question using the cheapest valid path."""
        start = time.time()

        # 1. Cache lookup (only when no multi-turn context override is active)
        if self.cache is not None and not context_note:
            cached = self.cache.get(question)
            if cached is not None:
                return {
                    "question": question,
                    "answer": cached["answer"],
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "latency_s": round(time.time() - start, 4),
                    "cache_hit": True,
                    "llm_skipped": True,
                    "retrieved_count": cached["retrieved_count"],
                    "retrieved_ids": cached.get("retrieved_ids", []),
                    "model": "cache",
                }

        # 2. Skip LLM for straightforward personal order-status queries
        if is_order_status_query(question):
            return {
                "question": question,
                "answer": ORDER_STATUS_RESPONSE,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "latency_s": round(time.time() - start, 4),
                "cache_hit": False,
                "llm_skipped": True,
                "retrieved_count": 0,
                "retrieved_ids": [],
                "model": "rule-order-skip",
            }

        # 3. TF-IDF Retrieval (top 2-3 entries)
        hits = self.retriever.retrieve(question, top_k=self.top_k)
        if not hits:
            return {
                "question": question,
                "answer": OUT_OF_SCOPE_RESPONSE,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "latency_s": round(time.time() - start, 4),
                "cache_hit": False,
                "llm_skipped": True,
                "retrieved_count": 0,
                "retrieved_ids": [],
                "model": "rule-low-similarity",
            }

        kb_snippet = "\n\n".join(entry.raw for entry, _ in hits)
        retrieved_ids = [entry.id for entry, _ in hits]
        user_prompt = f"{context_note}\nCustomer question: {question}".strip() if context_note else question
        text, tok_in, tok_out = call_llm(
            OPTIMIZED_SYSTEM_PROMPT.format(kb=kb_snippet),
            user_prompt,
        )
        latency_s = round(time.time() - start, 2)

        if self.cache is not None and text and not context_note:
            self.cache.set(question, text, retrieved_count=len(hits))

        return {
            "question": question,
            "answer": text,
            "input_tokens": tok_in,
            "output_tokens": tok_out,
            "total_tokens": tok_in + tok_out,
            "latency_s": latency_s,
            "cache_hit": False,
            "llm_skipped": False,
            "retrieved_count": len(hits),
            "retrieved_ids": retrieved_ids,
            "model": MODEL_NAME,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Optimized Brew Buddy evaluation.")
    parser.add_argument("--limit", type=int, default=0, help="Run only first N questions (0 = all).")
    parser.add_argument("--delay", type=float, default=4.2, help="Seconds between live LLM requests.")
    parser.add_argument("--no-cache", action="store_true", help="Disable cache for cold-run benchmarking.")
    args = parser.parse_args()

    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]

    if args.limit > 0:
        questions = questions[: args.limit]

    buddy = OptimizedBrewBuddy(use_cache=not args.no_cache)
    results = []
    for idx, q in enumerate(questions, start=1):
        res = buddy.answer(q)
        results.append(res)
        print(
            f"[{idx}/{len(questions)}] in={res['input_tokens']} "
            f"out={res['output_tokens']} k={res['retrieved_count']} "
            f"skip={res['llm_skipped']} cache={res['cache_hit']} "
            f"latency={res['latency_s']}s | {q}"
        )
        if idx < len(questions) and not res["llm_skipped"] and args.delay > 0:
            time.sleep(args.delay)

    with open(RESULTS_OPTIMIZED_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions ->", RESULTS_OPTIMIZED_PATH.name)


if __name__ == "__main__":
    main()
