# Daily Brew — Associate Software Engineer Take-Home Assignment

This repository contains my implementation of the **Daily Brew** take-home assignment:
- **Part B (Mandatory):** **Brew Buddy AI Assistant** — optimizing token usage and API cost using TF-IDF retrieval, order-status LLM skipping, and response caching, measured against the naive baseline.
- **Part C (Selected Optional Part):** **Order Tracking Support Tool** — a Flask + SQLite internal dashboard for support agents to search ~1,000 orders, inspect open tickets, spot warning flags, and edit suggested replies.

*(Part A was not selected per the assignment instructions.)*

---

## Tech Stack
- **Language:** Python 3.12.4
- **Part B:** `google-genai` (`gemini-3.5-flash-lite`), `scikit-learn` (TF-IDF + cosine similarity), `python-dotenv`, Python stdlib (`json`, `hashlib`, `re`, `time`)
- **Part C:** `Flask` 3.1.3, `sqlite3` (Python stdlib), HTML, CSS, Vanilla JavaScript

---

## Project Structure
```text
daily-brew-assignment/
├── AGENTS.md                        # AI coding instructions & development plan
├── AI_NOTES.md                      # Real AI mistakes caught + independent decision
├── README.md                        # Setup, architecture, results, and answers
├── .gitignore                       # Excludes .env, .venv/, *.db, and cache files
├── ai-logs/                         # Exported AI coding session transcript
├── part_b_brew_buddy/
│   ├── kb/                          # 18 Daily Brew knowledge base files (kb-001..kb-018)
│   ├── eval/
│   │   ├── questions.txt            # 15 evaluation customer questions
│   │   └── expected.md              # Ground-truth criteria for each question
│   ├── baseline.py                  # Naive full-KB baseline
│   ├── optimized.py                 # Cache -> Order-Skip -> TF-IDF RAG -> Gemini
│   ├── retrieval.py                 # TF-IDF + cosine similarity + Hinglish expansion
│   ├── cache.py                     # Persistent JSON cache with KB-hash invalidation
│   ├── config.py                    # Model, env loading, and INR cost calculation
│   ├── chat_service.py              # Conversational intent layer + bounded context
│   ├── chat_app.py                  # Flask web chatbot server (port 5001)
│   ├── test_local.py                # Local unit & regression tests (0 API calls)
│   ├── test_chat.py                 # Chatbot offline & optional --live tests
│   ├── templates/chat.html          # Customer-facing Brew Buddy chat UI
│   ├── static/                      # css/chat.css, js/chat.js
│   ├── requirements.txt
│   ├── .env.example
│   ├── results_baseline.json
│   └── results_optimized.json
└── part_c_order_tracker/
    ├── data/
    │   ├── orders.csv               # 4 original sample orders + 996 generated rows
    │   └── tickets.csv              # 2 original sample tickets + 3 test tickets
    ├── app.py                       # Flask routes (/, /search, /tickets)
    ├── database.py                  # SQLite schema, indexes, search, flags, replies
    ├── generate_data.py             # Deterministic 1,000-row CSV generator (seed=42)
    ├── test_backend.py              # Backend & SQLite unit tests
    ├── test_app.py                  # Flask test_client() route tests
    ├── templates/                   # base.html, index.html, search.html, tickets.html
    ├── static/                      # css/style.css, js/main.js
    └── requirements.txt
```

---

## Quick Start on Windows (Under 5 Minutes)

> Part B and Part C use separate virtual environments so they remain completely independent.

### 1. Part B — Brew Buddy AI Assistant
```powershell
cd d:\daily-brew-assignment\part_b_brew_buddy
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# Configure your Gemini API key
copy .env.example .env
# Edit .env and set: GEMINI_API_KEY=your_actual_key_here
```

Run local unit tests (0 API calls):
```powershell
.venv\Scripts\python.exe test_local.py
```

Run baseline and optimized evaluations (15 questions each):
```powershell
.venv\Scripts\python.exe baseline.py
.venv\Scripts\python.exe optimized.py --no-cache
```

Run the interactive Brew Buddy web chatbot:
```powershell
.venv\Scripts\python.exe chat_app.py
```
Open **http://127.0.0.1:5001** in your browser. (Uses a separate `chat_cache_store.json` so interactive chats never affect the 15-question benchmark.)

### 2. Part C — Order Tracking Support Tool
```powershell
cd d:\daily-brew-assignment\part_c_order_tracker
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# Run automated tests
.venv\Scripts\python.exe test_backend.py
.venv\Scripts\python.exe test_app.py

# Start the Flask web app
.venv\Scripts\python.exe app.py
```
Open **http://127.0.0.1:5000** in your browser.

---

## Part B: Results & Cost Comparison

Both versions were evaluated on the exact same **15 questions** (`eval/questions.txt`) using `gemini-3.5-flash-lite` (`--no-cache` for an honest cold-run comparison).

| Version | API Calls | Skipped / Cache Hits | Avg Input Tokens (Per Q / Per API Call) | Avg Output Tokens (Per Q / Per API Call) | Est. Cost / 1,000 Qs (₹) | Avg Latency (Per Q / Per API Call) | Good Answers |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 15 | 0 / 0 | 1,230.20 / 1,230.20 | 37.93 / 37.93 | **₹42.68** | 3.86s *(0.76s excl. Q1 429 retry)* / 3.86s | **15 / 15** |
| **Optimized** | 11 | 4 / 0 | **194.00** *(-84.2%)* / 264.55 | 38.47 / 52.45 | **₹14.20** *(-66.7%)* | **0.68s** / 0.92s | **15 / 15** |

### Cost Formula & Pricing Assumptions
- **Model:** `gemini-3.5-flash-lite` (standard paid rates: **$0.30 / 1M input tokens**, **$2.50 / 1M output tokens**).
- **Exchange rate:** `1 USD = ₹92.00`.
- **Formula per request:** `((input_tokens / 1,000,000) * 0.30 + (output_tokens / 1,000,000) * 2.50) * 92`
- **Cost per 1,000 questions:** `(sum of request costs / 15) * 1,000`
- **Actual monetary spend:** `₹0` (executed on Google AI Studio Free Tier, 15 RPM limit).

### How the Optimizations Work
1. **TF-IDF Retrieval (`retrieval.py`):** Indexes all 18 KB entries using `TfidfVectorizer` (unigrams + bigrams, English stop words, lightweight suffix stemming, and Hinglish-to-English synonym expansion). Only the **top 1–3 entries** above a cosine similarity threshold (`0.10`) are sent to Gemini. Queries below `0.10` (e.g., `"Who won the IPL?"`, `"Bengaluru cafe"`) return a safe out-of-scope response with **0 LLM tokens**.
2. **Order-Status LLM Skip (`optimized.py`):** Personal order-status questions (including Hinglish like `"mera order kab tak aayega?"` and order IDs like `"Check status of order DB10231"`) return a fixed support-handover message with **0 LLM tokens**, while policy/damage/return questions still route to the KB + LLM.
3. **Persistent Cache (`cache.py`):** Normalizes question text (lowercase, stripped punctuation), skips caching queries containing order IDs or 10-digit phone numbers, and invalidates automatically if any KB file changes (via SHA-256 hash). Verified repeat-query hit: `0` tokens, `0.0s` latency.

---

## Part B Bonus: Supporting a Dubai Launch
To support a Dubai launch without duplicating the codebase:
- Move country settings into a locale config (e.g., `locales/ae.json` vs `locales/in.json`) defining `currency: "AED"`, `delivery_days`, `support_hours`, and `languages: ["en", "ar"]`.
- Store localized KB entries in `kb/en/` and `kb/ar/` (or `kb/ae/`) and pass `locale` into `KBRetriever(kb_dir=...)` and `ResponseCache(namespace=locale)` so cache keys never mix Indian and UAE policies.
- Detect Arabic script (`[\u0600-\u06FF]`) to route to the Arabic KB/prompt, using multilingual embeddings or language-specific tokenization instead of English stop-word TF-IDF.

---

## Part C: Features, Indexes & Scalability

### Features Implemented
- **Dashboard (`/`):** Displays total orders (`1,000`), open tickets (`4`), delayed shipments, and repeat open-ticket customers, alongside the open-ticket queue.
- **Search (`/search`):** Looks up by phone number, order ID, or AWB and shows all matching customer orders **newest first**.
- **Warning Flags:**
  - **Delayed Shipment (`>7 days`):** Highlights `shipped` orders where `(reference_date - created_at) > 7 days`.
  - **Multiple Open Tickets:** Highlights customers with `> 1` `open` ticket (excluding `closed` tickets).
- **Editable Suggested Replies (`/`, `/tickets`):** Generates status-specific templates (`packed`, `shipped`, `delivered`, `returned`) in an editable `<textarea>` with **Copy Reply** and **Reset** buttons.

### Scalability Question: *"If we had 1 lakh (100,000) orders, would your search still be fast?"*
- **With CSVs, no:** Scanning a 100,000-row CSV on every request is **O(N)** linear time and wastes memory/I/O.
- **With SQLite + B-tree Indexes, yes:** `database.py` loads `orders.csv` into SQLite and creates B-tree indexes on `order_id`, `customer_phone`, `awb`, and `created_at DESC` (plus `tickets(customer_phone, status)`). Lookups become **O(log N)** (~17 comparisons for 100,000 rows), retrieving only the matching customer's orders in milliseconds. For high concurrency or millions of rows, the same schema and indexes migrate directly to PostgreSQL.

---

## Test Results
- `part_b_brew_buddy/test_local.py`: **PASSED** (0 API calls)
- `part_b_brew_buddy/test_chat.py`: **PASSED** (offline intent, route, benchmark-isolation, and API-key-non-exposure tests; 0 API calls)
- `part_c_order_tracker/test_backend.py`: **PASSED** (CSV generation, seed preservation, SQLite idempotency, indexes, search, newest-first ordering, delayed & multi-ticket flags, all 4 reply templates)
- `part_c_order_tracker/test_app.py`: **PASSED** (Flask `test_client()` for `/`, `/search`, `/tickets`, empty/invalid queries, warning badges, and Jinja2 `items` rendering)

---

## Known Limitations & Assumptions
1. **Delayed-shipment date assumption:** `orders.csv` provides `created_at` (order creation timestamp) and does not include a separate `shipped_at` column. Therefore, `is_order_delayed()` measures `(reference_date - created_at) > 7 days` for orders currently in `shipped` status.
2. **No live messaging integration:** Per the assignment, suggested replies are edited and copied by agents rather than sent via WhatsApp/email APIs, and ticket status changes are not persisted from the UI.
3. **Free-tier rate limits:** Gemini Free Tier enforces 15 RPM on `gemini-3.5-flash-lite`, so batch evaluations use a 4.2s inter-request delay.

---

## What I Would Improve With Another Week
- Add a separate `shipped_at` timestamp in `orders` so dispatch delay is measured from actual courier handoff rather than `created_at`.
- Add ticket status updates (`open` → `closed`) and agent notes persisted in SQLite.
- Add semantic embeddings alongside TF-IDF for broader Hinglish/typo tolerance in Part B, plus an automated LLM-as-a-judge regression suite in CI.
