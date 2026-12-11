"""baseline.py: the naive version. Sends the WHOLE knowledge base every time."""

import argparse
import glob
import json
import time

from google import genai
from google.genai import errors, types

from config import (
    GEMINI_API_KEY,
    KB_DIR,
    MODEL_NAME,
    QUESTIONS_PATH,
    RESULTS_BASELINE_PATH,
)

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""

_client = None


def get_client() -> genai.Client:
    """Return a lazily initialized Gemini API client."""
    global _client
    if _client is None:
        if not GEMINI_API_KEY or GEMINI_API_KEY == "your_api_key_here":
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add your key to part_b_brew_buddy/.env"
            )
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def load_kb() -> str:
    """Load and concatenate every file in the knowledge base directory."""
    text = ""
    for path in sorted(glob.glob(str(KB_DIR / "*"))):
        with open(path, encoding="utf-8") as f:
            text += f.read() + "\n"
    return text


def call_llm(system: str, user: str, model: str = MODEL_NAME) -> tuple[str, int, int]:
    """Call Gemini API and return (answer_text, input_tokens, output_tokens)."""
    client = get_client()
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=model,
                contents=user,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.2,
                ),
            )
            break
        except errors.ClientError as exc:
            if exc.code == 429 and attempt == 0:
                print("Rate limit hit (429); waiting 45s before retrying...")
                time.sleep(45)
                continue
            raise
    answer_text = (response.text or "").strip()
    usage = response.usage_metadata
    input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
    # Include any reasoning/thinking tokens in output_tokens via total - prompt when available
    total_tokens = int(getattr(usage, "total_token_count", 0) or 0)
    candidates_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
    output_tokens = max(candidates_tokens, total_tokens - input_tokens) if total_tokens else candidates_tokens
    return answer_text, input_tokens, output_tokens


def answer(question: str) -> dict:
    """Answer a single customer question using the full knowledge base."""
    kb = load_kb()
    kb_count = len(glob.glob(str(KB_DIR / "*")))
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    latency_s = round(time.time() - start, 2)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "total_tokens": tok_in + tok_out,
        "latency_s": latency_s,
        "cache_hit": False,
        "llm_skipped": False,
        "retrieved_count": kb_count,
        "model": MODEL_NAME,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Baseline Brew Buddy evaluation.")
    parser.add_argument("--limit", type=int, default=0, help="Run only first N questions (0 = all).")
    parser.add_argument("--delay", type=float, default=4.2, help="Seconds to wait between requests (free-tier 15 RPM).")
    args = parser.parse_args()

    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]

    if args.limit > 0:
        questions = questions[: args.limit]

    results = []
    for idx, q in enumerate(questions, start=1):
        res = answer(q)
        results.append(res)
        print(
            f"[{idx}/{len(questions)}] in={res['input_tokens']} "
            f"out={res['output_tokens']} latency={res['latency_s']}s | {q}"
        )
        if idx < len(questions) and args.delay > 0:
            time.sleep(args.delay)

    with open(RESULTS_BASELINE_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions ->", RESULTS_BASELINE_PATH.name)


if __name__ == "__main__":
    main()
