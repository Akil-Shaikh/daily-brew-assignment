"""Conversational intent layer and bounded-context wrapper around OptimizedBrewBuddy."""

import re
import time

from config import BASE_DIR
from optimized import OptimizedBrewBuddy

CHAT_CACHE_PATH = BASE_DIR / "chat_cache_store.json"
MAX_HISTORY_MESSAGES = 4
MAX_HISTORY_CHARS = 400

_INTENT_RULES: list[tuple[str, list[str], str]] = [
    (
        "greeting",
        [
            r"^(?:hi+|hello+|hey+|hii+|helo+|namaste|hola)(?:\s+(?:there|brew\s*buddy|buddy))?$",
            r"^good\s+(?:morning|afternoon|evening)(?:\s+(?:brew\s*buddy|buddy))?$",
        ],
        "Hey there! Welcome to Daily Brew. I'm Brew Buddy — ask me about cold brew brewing, storage, caffeine, offers, or your order status!",
    ),
    (
        "small_talk",
        [
            r"^how\s+are\s+(?:you|u)(?:\s+doing)?(?:\s+today)?$",
            r"^what'?s\s+up$",
            r"^how(?:'s|\s+is)\s+it\s+going$",
            r"^all\s+good$",
        ],
        "Doing great and freshly brewed! How can I help you with Daily Brew coffee or an order today?",
    ),
    (
        "gratitude",
        [
            r"^(?:thanks|thank\s+you|thx|ty|shukriya)(?:\s+(?:so\s+much|a\s+lot|very\s+much|brew\s*buddy))?$",
        ],
        "You're very welcome! Let me know if you have any other questions about Daily Brew.",
    ),
    (
        "farewell",
        [
            r"^(?:bye+|good\s*bye|see\s+(?:you|ya)(?:\s+soon|\s+later)?|take\s+care)$",
        ],
        "Goodbye! Enjoy your Daily Brew coffee, and feel free to reach out anytime.",
    ),
    (
        "identity",
        [
            r"^(?:who|what)\s+are\s+you$",
            r"^what\s+can\s+you\s+do(?:\s+for\s+me)?$",
            r"^(?:help|help\s+me)$",
            r"^how\s+can\s+you\s+help(?:\s+me)?$",
        ],
        (
            "I'm Brew Buddy, Daily Brew's AI support assistant! I can help with cold brew & instant coffee "
            "preparation, storage guidelines, caffeine info, ingredients, shipping/returns, offers, and "
            "connecting you to support for order tracking."
        ),
    ),
]


def _normalize_for_intent(text: str) -> str:
    cleaned = re.sub(r"[^\w\s']", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def detect_conversational_intent(message: str) -> tuple[str, str] | None:
    """Return (intent_name, reply_text) for pure conversational messages, else None."""
    normalized = _normalize_for_intent(message)
    if not normalized:
        return None
    for intent_name, patterns, reply_text in _INTENT_RULES:
        if any(re.match(pat, normalized) for pat in patterns):
            return intent_name, reply_text
    return None


def _build_bounded_context(history: list[dict] | None) -> str:
    """Format up to the last 4 messages within a strict character budget for follow-ups."""
    if not history or not isinstance(history, list):
        return ""
    recent = history[-MAX_HISTORY_MESSAGES:]
    lines: list[str] = []
    for item in recent:
        if not isinstance(item, dict):
            continue
        role = "Customer" if item.get("role") == "user" else "Brew Buddy"
        content = str(item.get("content", "")).strip()
        if content:
            lines.append(f"{role}: {content[:120]}")
    joined = "\n".join(lines)
    if len(joined) > MAX_HISTORY_CHARS:
        joined = joined[-MAX_HISTORY_CHARS:]
    return f"Recent conversation:\n{joined}" if joined else ""


def _is_likely_followup(message: str) -> bool:
    """Use conversation history only for short/referential follow-ups so cache stays effective."""
    words = message.strip().split()
    if len(words) <= 5 and bool(re.search(r"\b(it|that|those|them|this|one|more|about)\b", message.lower())):
        return True
    return False


def handle_chat_message(
    message: str,
    history: list[dict] | None = None,
    buddy: OptimizedBrewBuddy | None = None,
) -> dict:
    """Route a chat message through conversational intent detection or OptimizedBrewBuddy."""
    start = time.time()
    clean_msg = (message or "").strip()

    # 1. Lightweight conversational intent check (0 LLM tokens, 0 KB retrieval)
    conv = detect_conversational_intent(clean_msg)
    if conv is not None:
        intent_name, reply_text = conv
        return {
            "reply": reply_text,
            "intent": intent_name,
            "metadata": {
                "model": "intent-rule",
                "latency_s": round(time.time() - start, 4),
                "input_tokens": 0,
                "output_tokens": 0,
                "cache_hit": False,
                "llm_skipped": True,
                "retrieved_kb_ids": [],
            },
        }

    # 2. Delegate to OptimizedBrewBuddy (Cache -> Order Skip -> TF-IDF RAG -> Gemini)
    active_buddy = buddy or OptimizedBrewBuddy(use_cache=True, cache_path=CHAT_CACHE_PATH)
    context_note = _build_bounded_context(history) if _is_likely_followup(clean_msg) else ""
    res = active_buddy.answer(clean_msg, context_note=context_note)

    model_used = res.get("model", "")
    if res.get("cache_hit"):
        intent = "cache_hit"
    elif model_used == "rule-order-skip":
        intent = "order_skip"
    elif model_used == "rule-low-similarity":
        intent = "out_of_scope"
    else:
        intent = "kb_answer"

    return {
        "reply": res["answer"],
        "intent": intent,
        "metadata": {
            "model": model_used,
            "latency_s": res["latency_s"],
            "input_tokens": res["input_tokens"],
            "output_tokens": res["output_tokens"],
            "cache_hit": res["cache_hit"],
            "llm_skipped": res["llm_skipped"],
            "retrieved_kb_ids": res.get("retrieved_ids", []),
        },
    }
