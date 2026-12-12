"""Configuration and pricing constants for Part B (Brew Buddy)."""

from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API") or "").strip()

# Default economical Gemini model (verified via Google AI pricing & API availability)
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

# Official standard paid-tier pricing (USD per 1M tokens) for cost estimation
# Source: Google AI / Gemini API pricing
MODEL_PRICING_USD_PER_1M = {
    "gemini-3.5-flash-lite": {"input": 0.30, "output": 2.50},
    "gemini-3.8-flash": {"input": 0.75, "output": 3.75},
}

# Explicit USD to INR conversion rate used for cost-per-1,000-questions reporting
USD_TO_INR = 92.0

KB_DIR = BASE_DIR / "kb"
QUESTIONS_PATH = BASE_DIR / "eval" / "questions.txt"
RESULTS_BASELINE_PATH = BASE_DIR / "results_baseline.json"
RESULTS_OPTIMIZED_PATH = BASE_DIR / "results_optimized.json"
CACHE_PATH = BASE_DIR / "cache_store.json"


def estimate_cost_inr(input_tokens: int, output_tokens: int, model: str = MODEL_NAME) -> float:
    """Calculate estimated API cost in INR from actual token counts."""
    pricing = MODEL_PRICING_USD_PER_1M.get(model, MODEL_PRICING_USD_PER_1M["gemini-3.5-flash-lite"])
    input_usd = (input_tokens / 1_000_000) * pricing["input"]
    output_usd = (output_tokens / 1_000_000) * pricing["output"]
    return (input_usd + output_usd) * USD_TO_INR
