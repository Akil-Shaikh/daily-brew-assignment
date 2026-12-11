# AI Notes — Working With AI Coding Tools

This document records **three real mistakes or suboptimal outputs** produced by the AI assistant during this project (how each was caught and fixed) and **one independent technical decision** made against the AI's suggestion.

---

## 1. Real AI Mistakes & Suboptimal Outputs

### Mistake 1: Jinja2 `dict.items` Method Collision in Part C Templates
- **What AI generated:** In `part_c_order_tracker/templates/index.html`, `tickets.html`, and `search.html`, the AI rendered order items using dot notation: `{{ order.items }}` and `{{ item.latest_order.items }}`.
- **How it was detected:** When testing the live Flask UI in the browser, the Orders column and Latest Order card rendered `<built-in method items of dict object at 0x0000013946A8D100>` instead of `"Cold Brew 6-pack x1"`. In Jinja2, dot notation checks Python object attributes and methods before dictionary keys, so `.items` resolved to `dict.items()`.
- **How it was fixed:** Changed all three templates to explicit dictionary bracket notation (`{{ order['items'] }}` and `{{ item.latest_order['items'] }}`) and added regression assertions in `test_app.py` to verify `"built-in method items"` never appears in rendered HTML.
- **Lesson learned:** Never rely on Jinja2 dot notation for dictionary keys that collide with Python `dict` method names (`items`, `keys`, `values`, `get`, `update`).

### Mistake 2: Q1 Answer Completeness Regression & Order-Status Pattern Gap (`optimized.py`)
- **What AI generated:** The initial `OPTIMIZED_SYSTEM_PROMPT` in `part_b_brew_buddy/optimized.py` only told Gemini to answer from the retrieved excerpts without instructing it to preserve key conditions. Additionally, `_ORDER_STATUS_PATTERNS` only matched `"order status"` literally.
- **How it was detected:** Auditing `results_optimized.json` against `eval/expected.md` revealed that on Q1 (*"How long does cold brew last after opening?"*), the model answered `"within 7 days"` but omitted the required `"2–6°C"` refrigeration temperature (scoring 14/15). Local edge-case testing also showed `"Check status of order DB10231"` missed the order-status skip.
- **How it was fixed:** Updated `OPTIMIZED_SYSTEM_PROMPT` to explicitly preserve temperatures, timeframes, quantities, and next steps; expanded `_ORDER_STATUS_PATTERNS` for `"status ... order"` and `DB\d+` order IDs; added `test_local.py` regression tests; and re-ran `optimized.py --no-cache` (bringing answer quality to 15/15).
- **Lesson learned:** Shorter RAG prompts can cause LLMs to over-compress answers and drop secondary constraints unless the prompt explicitly asks to preserve them, and regex routers need negative and positive edge-case tests.

### Mistake 3: Windows SQLite Connection Locking & Overly Broad HTML Test Assertion
- **What AI generated:** `database.py` initially returned a raw `sqlite3.Connection` used with `with get_connection(...) as conn:`. On Windows, Python's `sqlite3.Connection.__exit__` commits/rolls back transactions but does **not** close the file handle. Separately, `test_app.py` checked `html.index("DB10233") < html.index("DB10231")` across the whole page.
- **How it was detected:** Running `test_backend.py` failed with `PermissionError: [WinError 32]` during `TemporaryDirectory()` cleanup on Windows, and `test_app.py` failed because the `"Try: DB10231"` sample link at the top of `search.html` appeared before the `<tbody>` table.
- **How it was fixed:** Wrapped `get_connection()` in `@contextlib.contextmanager` with `finally: conn.close()`, and scoped the `test_app.py` ordering check to the `<tbody>` section of the HTML.
- **Lesson learned:** Always close SQLite connections explicitly in a `finally` block on Windows, and scope HTML assertions to the specific DOM section under test.

---

## 2. Independent Decision Made Against AI's Suggestion

- **Decision:** Keep `baseline.py` and `results_baseline.json` completely frozen as an untouched control group, and standardize all project configuration and documentation on `GEMINI_API_KEY` (only supporting `GEMINI_API` as an internal fallback in `config.py`).
- **Why:** During Part B debugging and optimization, it is tempting to tweak the baseline prompt or re-run baseline alongside optimized changes, or to change `.env.example` to match a local variable name (`GEMINI_API`). Keeping the baseline frozen ensures an honest, apples-to-apples comparison, and keeping `GEMINI_API_KEY` as the documented standard ensures anyone cloning the repo can follow `.env.example` and `README.md` without confusion.
