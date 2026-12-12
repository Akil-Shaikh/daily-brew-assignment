"""TF-IDF + cosine similarity retriever for Part B (Brew Buddy)."""

import glob
import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import KB_DIR

# Lightweight Hinglish-to-English synonym expansion for common customer phrasing
HINGLISH_SYNONYMS = {
    "kitne": "how many",
    "kitna": "how much",
    "din": "days",
    "chalega": "last shelf life expire storage",
    "chalta": "last shelf life",
    "kab": "when",
    "tak": "until by",
    "aayega": "arrive delivery ship",
    "milega": "deliver get",
    "kahan": "where",
    "hai": "is",
    "mera": "my",
    "paani": "water",
    "doodh": "milk",
    "kaise": "how",
    "banaye": "make prepare brew",
    "banate": "make prepare brew",
    "daam": "price cost",
    "kimat": "price cost",
    "wapas": "return refund",
    "toota": "damaged broken",
    "kharab": "spoiled damaged",
}


@dataclass
class KBEntry:
    id: str
    topic: str
    text: str
    raw: str


def load_kb_entries() -> list[KBEntry]:
    """Load and parse each knowledge base file into structured KBEntry objects."""
    entries: list[KBEntry] = []
    for path in sorted(glob.glob(str(KB_DIR / "*"))):
        with open(path, encoding="utf-8") as f:
            raw = f.read().strip()
        entry_id = ""
        topic = ""
        text = ""
        for line in raw.splitlines():
            if line.startswith("id:"):
                entry_id = line.split(":", 1)[1].strip()
            elif line.startswith("topic:"):
                topic = line.split(":", 1)[1].strip()
            elif line.startswith("text:"):
                text = line.split(":", 1)[1].strip()
        if entry_id and text:
            entries.append(KBEntry(id=entry_id, topic=topic, text=text, raw=raw))
    return entries


def expand_hinglish(query: str) -> str:
    """Append English equivalents for common Hinglish tokens and phrases to help TF-IDF matching."""
    q_lower = query.lower()
    expansions: list[str] = []

    # Handle negated spoilage / shelf-life questions ("coffee kab tak kharab nahi hogi")
    is_shelf_life_phrase = bool(
        re.search(r"\b(kharab\s+nahi|kab\s+(?:tak|tab)\s+kharab)\b", q_lower)
    )
    if is_shelf_life_phrase:
        expansions.append("shelf life fresh last storage days weeks months refrigerate")

    tokens = re.findall(r"[a-zA-Z0-9]+", q_lower)
    for t in tokens:
        if t == "kharab" and is_shelf_life_phrase:
            continue
        if t in HINGLISH_SYNONYMS:
            expansions.append(HINGLISH_SYNONYMS[t])

    if not expansions:
        return query
    return f"{query} {' '.join(expansions)}"


def simple_stem_text(text: str) -> str:
    """Apply lightweight suffix stripping so inflections (arrived/arrives, leaking/leaked) match."""
    tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())
    stemmed = []
    for tok in tokens:
        if len(tok) > 4:
            tok = re.sub(r"(ing|ied|ies|ed|es|s)$", "", tok)
        elif len(tok) > 3 and tok.endswith("s"):
            tok = tok[:-1]
        stemmed.append(tok)
    return " ".join(stemmed)


class KBRetriever:
    """Retrieves top-k relevant KB entries using TF-IDF cosine similarity."""

    def __init__(self, entries: list[KBEntry] | None = None, min_score: float = 0.10):
        self.entries = entries if entries is not None else load_kb_entries()
        self.min_score = min_score
        corpus = [
            simple_stem_text(f"{e.topic.replace('-', ' ')} {e.text}")
            for e in self.entries
        ]
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self.doc_matrix = self.vectorizer.fit_transform(corpus) if corpus else None

    def retrieve(self, query: str, top_k: int = 3) -> list[tuple[KBEntry, float]]:
        """Return up to top_k (KBEntry, score) pairs above min_score, sorted descending."""
        if not self.entries or self.doc_matrix is None:
            return []
        expanded = simple_stem_text(expand_hinglish(query))
        query_vec = self.vectorizer.transform([expanded])
        scores = cosine_similarity(query_vec, self.doc_matrix).flatten()
        ranked_indices = scores.argsort()[::-1]

        results: list[tuple[KBEntry, float]] = []
        for idx in ranked_indices[:top_k]:
            score = float(scores[idx])
            if score >= self.min_score:
                results.append((self.entries[idx], round(score, 4)))
        return results
