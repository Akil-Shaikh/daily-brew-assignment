"""Tests for the Brew Buddy Flask web chatbot (offline unit/route tests + optional --live)."""

import argparse
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import chat_app
import chat_service
import config
from optimized import OptimizedBrewBuddy


def run_offline_tests() -> None:
    with tempfile.TemporaryDirectory() as td:
        temp_cache = Path(td) / "test_chat_cache.json"
        buddy = OptimizedBrewBuddy(use_cache=True, cache_path=temp_cache)
        flask_app = chat_app.create_app(buddy=buddy)
        flask_app.config["TESTING"] = True
        client = flask_app.test_client()

        # 1. GET / renders UI without exposing any API key
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        assert "Brew Buddy" in html
        assert "Brewing guide" in html
        assert "Track my order" in html
        assert "Clear Chat" in html
        if config.GEMINI_API_KEY:
            assert config.GEMINI_API_KEY not in html

        # 2. Invalid/empty POST /api/chat requests
        assert client.post("/api/chat", json={}).status_code == 400
        assert client.post("/api/chat", json={"message": "   "}).status_code == 400
        assert client.post("/api/chat", data="not-json", content_type="text/plain").status_code == 400

        # 3. Conversational intents MUST NOT call Gemini (patch call_llm to fail if called)
        with patch("optimized.call_llm", side_effect=AssertionError("LLM should not be called!")):
            conversational_cases = [
                ("Hi", "greeting"),
                ("Good morning!", "greeting"),
                ("How are you?", "small_talk"),
                ("Thank you", "gratitude"),
                ("Who are you?", "identity"),
                ("Bye!", "farewell"),
            ]
            for msg, expected_intent in conversational_cases:
                r = client.post("/api/chat", json={"message": msg})
                assert r.status_code == 200
                data = r.get_json()
                assert data["intent"] == expected_intent, f"{msg!r} -> {data['intent']}"
                assert data["metadata"]["llm_skipped"] is True
                assert data["metadata"]["input_tokens"] == 0
                assert data["metadata"]["output_tokens"] == 0

            # 4. Order-status & unrelated queries also skip LLM cleanly
            r_order = client.post("/api/chat", json={"message": "Where is my order?"})
            assert r_order.status_code == 200
            d_order = r_order.get_json()
            assert d_order["intent"] == "order_skip"
            assert "order number" in d_order["reply"].lower()

            r_off = client.post("/api/chat", json={"message": "Who won the IPL?"})
            assert r_off.status_code == 200
            d_off = r_off.get_json()
            assert d_off["intent"] == "out_of_scope"
            assert "Daily Brew" in d_off["reply"]

        # 5. Greeting prefix + real product question must NOT be classified as a greeting
        assert chat_service.detect_conversational_intent("Hi, how long does cold brew last?") is None

        # 6. Verify static JS does not contain any API key
        js_text = Path(config.BASE_DIR / "static" / "js" / "chat.js").read_text(encoding="utf-8")
        assert "GEMINI_API" not in js_text
        assert "AIza" not in js_text

    print("ALL CHATBOT OFFLINE TESTS PASSED (0 API calls)")


def run_live_tests() -> None:
    with tempfile.TemporaryDirectory() as td:
        temp_cache = Path(td) / "live_chat_cache.json"
        buddy = OptimizedBrewBuddy(use_cache=True, cache_path=temp_cache)
        flask_app = chat_app.create_app(buddy=buddy)
        flask_app.config["TESTING"] = True
        client = flask_app.test_client()

        live_cases = [
            ("How do I prepare cold brew?", ["1 part", "8 parts"]),
            ("How long does cold brew last after opening?", ["7 days", "2"]),
            ("What is the caffeine content?", ["150 mg"]),
            ("Is it okay to drink coffee during pregnancy?", ["doctor"]),
            ("cold brew kitne din chalega?", ["7 days"]),
        ]
        for idx, (msg, expected_terms) in enumerate(live_cases):
            r = client.post("/api/chat", json={"message": msg})
            assert r.status_code == 200, f"Failed on {msg}: {r.get_data(as_text=True)}"
            data = r.get_json()
            reply_lower = data["reply"].lower()
            for term in expected_terms:
                assert term.lower() in reply_lower, f"Missing {term!r} in reply for {msg!r}: {data['reply']}"
            print(
                f"LIVE [{idx+1}/{len(live_cases)}] intent={data['intent']} "
                f"kb={data['metadata']['retrieved_kb_ids']} "
                f"tokens={data['metadata']['input_tokens']}+{data['metadata']['output_tokens']} | {msg}"
            )
            if idx < len(live_cases) - 1:
                time.sleep(4.2)

    print("ALL CHATBOT LIVE TESTS PASSED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Also run live Gemini API chatbot tests.")
    args = parser.parse_args()
    run_offline_tests()
    if args.live:
        run_live_tests()
