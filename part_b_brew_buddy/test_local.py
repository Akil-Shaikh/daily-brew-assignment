"""Local unit & regression tests for Part B (0 Gemini API calls)."""

import json
import tempfile
from pathlib import Path

import baseline
import cache
import config
import optimized
import retrieval


def run_all_tests() -> None:
    # 1. KB loading & mandatory entries
    entries = retrieval.load_kb_entries()
    assert 15 <= len(entries) <= 20, f"Expected 15-20 KB entries, got {len(entries)}"
    entry_ids = {e.id for e in entries}
    for req_id in ("kb-001", "kb-002", "kb-003", "kb-004", "kb-005"):
        assert req_id in entry_ids, f"Missing mandatory KB entry: {req_id}"
    assert len(baseline.load_kb()) > 0

    # 2. Evaluation dataset count
    with open(config.QUESTIONS_PATH, encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]
    assert len(questions) == 15, f"Expected 15 questions, got {len(questions)}"

    # 3. Retrieval relevance & low-similarity fallback
    retriever = retrieval.KBRetriever()
    assert retriever.retrieve("Who won the IPL?", top_k=3) == []
    assert retriever.retrieve("Do you have a physical cafe in Bengaluru where I can sit and work?", top_k=3) == []
    assert retriever.retrieve("How long does cold brew last after opening?", top_k=3)[0][0].id == "kb-001"
    assert retriever.retrieve("How do I make cold brew at home?", top_k=3)[0][0].id == "kb-002"
    assert retriever.retrieve("Is it okay to drink coffee during pregnancy?", top_k=3)[0][0].id == "kb-003"
    assert retriever.retrieve("How much caffeine is in one bottle of Daily Brew cold brew?", top_k=3)[0][0].id == "kb-005"

    # 4. Hinglish query handling
    h_hits = [e.id for e, _ in retriever.retrieve("cold brew kitne din chalega?", top_k=3)]
    assert "kb-001" in h_hits and "kb-015" in h_hits, f"Hinglish retrieval failed: {h_hits}"
    h_shelf_hits = [e.id for e, _ in retriever.retrieve("coffee kab tak kharab nahi hogi", top_k=3)]
    assert "kb-001" in h_shelf_hits and "kb-015" in h_shelf_hits, f"Hinglish shelf-life retrieval failed: {h_shelf_hits}"
    h_spoiled_hits = [e.id for e, _ in retriever.retrieve("mera cold brew kharab aaya hai", top_k=3)]
    assert "kb-013" in h_spoiled_hits or "kb-014" in h_spoiled_hits, f"Hinglish spoiled retrieval failed: {h_spoiled_hits}"

    # 5. Personal order-status detection (should trigger skip)
    should_skip = [
        "Check status of order DB10231",
        "Where is order DB10231?",
        "Check order DB10231",
        "Mera order kab tak aayega?",
        "My order hasn't arrived yet, can you check where it is?",
    ]
    for q in should_skip:
        assert optimized.is_order_status_query(q), f"Expected order-status skip=True for: {q!r}"

    # 6. Regression tests: must NOT trigger personal order-status skip
    should_not_skip = [
        "When do orders usually ship?",
        "What is your delivery policy?",
        "My order arrived damaged.",
        "I want to return my order.",
        "How long do orders take to ship?",
        "This is ridiculous! My cold brew bottle arrived leaking and nobody is replying. Fix this right now!",
    ]
    for q in should_not_skip:
        assert not optimized.is_order_status_query(q), f"Expected order-status skip=False for: {q!r}"

    # 7. Cache hit, miss, KB-hash invalidation, and PII protection
    with tempfile.TemporaryDirectory() as td:
        cpath = Path(td) / "cache.json"
        c = cache.ResponseCache(cpath)
        assert c.get("How do I make cold brew at home?") is None
        c.set("How do I make cold brew at home?", "1:8 ratio", 2)
        hit = c.get("  how do i make cold brew at home?! ")
        assert hit is not None and hit["answer"] == "1:8 ratio"

        payload = json.loads(cpath.read_text(encoding="utf-8"))
        payload["kb_hash"] = "stale-hash"
        cpath.write_text(json.dumps(payload), encoding="utf-8")
        c2 = cache.ResponseCache(cpath)
        assert c2.get("How do I make cold brew at home?") is None

        c2.set("Check status of order DB10231", "handover", 0)
        assert c2.get("Check status of order DB10231") is None
        c2.set("My phone is 9876500011", "thanks", 0)
        assert c2.get("My phone is 9876500011") is None

    print("ALL LOCAL TESTS PASSED (0 API calls)")


if __name__ == "__main__":
    run_all_tests()
