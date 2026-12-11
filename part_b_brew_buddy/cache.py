"""Persistent JSON response cache with KB-hash invalidation for Part B."""

import glob
import hashlib
import json
import re
from pathlib import Path

from config import CACHE_PATH, KB_DIR


def compute_kb_hash() -> str:
    """Return a SHA-256 digest of all KB files so cache invalidates on KB edits."""
    hasher = hashlib.sha256()
    for path in sorted(glob.glob(str(KB_DIR / "*"))):
        with open(path, "rb") as f:
            hasher.update(Path(path).name.encode("utf-8"))
            hasher.update(f.read())
    return hasher.hexdigest()


def normalize_question(question: str) -> str:
    """Normalize casing, punctuation, and whitespace for cache key matching."""
    cleaned = re.sub(r"[^\w\s]", "", question.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def contains_personal_info(question: str) -> bool:
    """Avoid caching questions that contain order IDs or 10-digit phone numbers."""
    has_order_id = bool(re.search(r"\bDB\d{4,}\b", question, re.IGNORECASE))
    has_phone = bool(re.search(r"\b\d{10}\b", question))
    return has_order_id or has_phone


class ResponseCache:
    """File-backed cache mapping normalized questions to grounded answers."""

    def __init__(self, cache_path: Path = CACHE_PATH):
        self.cache_path = cache_path
        self.kb_hash = compute_kb_hash()
        self._data: dict[str, dict] = self._load()

    def _load(self) -> dict[str, dict]:
        if not self.cache_path.exists():
            return {}
        try:
            with open(self.cache_path, encoding="utf-8") as f:
                payload = json.load(f)
            if payload.get("kb_hash") != self.kb_hash:
                return {}
            return payload.get("entries", {})
        except (json.JSONDecodeError, OSError):
            return {}

    def _save(self) -> None:
        payload = {"kb_hash": self.kb_hash, "entries": self._data}
        with open(self.cache_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    def get(self, question: str) -> dict | None:
        """Return cached entry dict if present and safe to reuse, else None."""
        if contains_personal_info(question):
            return None
        key = normalize_question(question)
        return self._data.get(key)

    def set(self, question: str, answer_text: str, retrieved_count: int) -> None:
        """Store a grounded answer in the persistent cache."""
        if contains_personal_info(question):
            return
        key = normalize_question(question)
        self._data[key] = {
            "answer": answer_text,
            "retrieved_count": retrieved_count,
        }
        self._save()
