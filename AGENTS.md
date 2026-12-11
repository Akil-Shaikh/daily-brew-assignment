# AGENTS.md – Daily Brew Associate Software Engineer Assignment

## 1. Project Overview

We are developing a take-home technical assignment for an Associate Software Engineer / Tech Intern position.

The assignment is based on a fictional Direct-to-Consumer (D2C) coffee company called **Daily Brew**, which sells cold brew, coffee beans and instant coffee online.

The assignment has three parts:

- Part A: Product page template + offer banner.
- Part B: Improve the Brew Buddy AI customer-support assistant.
- Part C: Build an internal order-tracking tool for the customer-support team.

**Our selected implementation:**
- Part B is mandatory.
- Part C is selected as the optional part.
- Part A will not be implemented unless explicitly requested.

The objective is to build two working, well-tested applications that demonstrate Python development, AI integration, retrieval, API optimization, data handling, problem-solving and responsible use of AI coding tools.

Expected assignment effort: 12–15 hours.
Submission deadline: Five days from receiving the assignment.

---

## 2. Your Role as AI Coding Assistant

Act as an experienced Python developer, software architect and technical mentor.

Your responsibility is to help me implement the assignment step by step.

IMPORTANT WORKING RULES:

1. Do not generate the entire application blindly in one response.
2. First inspect the existing project and understand its structure.
3. Understand the assignment requirements before writing code.
4. Break the work into small, manageable development tasks.
5. Explain what each component does before implementing complex functionality.
6. Write clean, readable, modular and maintainable code.
7. Avoid unnecessary dependencies and complicated architectures.
8. Do not introduce technologies that are not needed.
9. Never invent test results, API usage, token counts, performance metrics or costs.
10. Test the implementation rather than assuming generated code works.
11. When an error occurs, investigate its actual cause instead of applying random fixes.
12. Preserve existing working code when making changes.
13. Do not rewrite entire files when a small modification is sufficient.
14. Keep the project compatible with Windows 11.
15. Explain important technical decisions in beginner-friendly language.

I am learning software development and AI integration. I want to understand the code I submit because I may have to explain and extend it during a 60-minute technical interview.

For every significant implementation, explain:
- What we are building.
- Why it is needed.
- How it works.
- How the code works.
- How to test it.
- What potential problems to look for.

Proceed one milestone at a time. Wait for confirmation before moving to the next major milestone.

---

# PART B – BREW BUDDY AI ASSISTANT (MANDATORY)

## 3. Problem Statement

Daily Brew currently has an AI customer-support assistant called Brew Buddy.

Customers ask questions such as:

- How do I make cold brew at home?
- How long does cold brew last after opening?
- Is it okay to drink coffee during pregnancy?
- My order hasn't arrived.

The current implementation is inefficient because:

1. It sends the entire knowledge base with every customer question.
2. It always uses a large model.
3. It consumes unnecessary input tokens.
4. It increases API costs.

Our objective is:

**Make Brew Buddy cheaper without making its answers worse, and prove the improvement using actual measurements.**

We must build the original baseline implementation and compare it against our optimized implementation.

## 4. Technology Stack for Part B

Use:

- Python 3.12 or a compatible Python version.
- Gemini API for LLM integration.
- Google Gen AI Python SDK.
- Scikit-learn for TF-IDF retrieval.
- JSON or YAML files for the knowledge base.
- Python standard libraries for timing, caching and logging.

Use an affordable Gemini model that is currently available through the API.

Do not assume a model name, free-tier availability or pricing. Verify the currently supported model and its pricing before implementation.

Do not use LangChain, vector databases, Hugging Face or complex RAG frameworks unless explicitly justified.

The objective is to implement the retrieval pipeline ourselves so that I understand how it works.

## 5. Knowledge Base

Create a directory:

`part_b_brew_buddy/kb/`

The assignment provides these five mandatory knowledge base entries.

### kb-001 – Storage

Keep Daily Brew cold brew refrigerated at 2–6°C. Once opened, finish within 7 days. Store coffee beans in an airtight container away from sunlight; use within 4 weeks of opening.

### kb-002 – Brewing

For cold brew at home, mix 1 part coarse-ground coffee with 8 parts cold water, steep in the fridge for 12–16 hours, then strain.

### kb-003 – Health Safety

Daily Brew products are food, not medicine. For pregnancy, heart conditions, or medication questions, advise the customer to consult their doctor. Never give medical advice.

### kb-004 – Orders

Orders ship in 1–2 business days. Delivery takes 3–7 business days depending on pin code. For order status, ask for the order number and hand over to the support team.

### kb-005 – Caffeine

One 200 ml bottle of Daily Brew cold brew has about 150 mg caffeine. One cup of our instant coffee has about 60 mg.

Add another 10–15 realistic knowledge base entries covering:

- Brewing methods.
- Product details.
- Ingredients.
- Instant coffee preparation.
- Coffee bean storage.
- Offers and discounts.
- Refund policies.
- Shipping policies.
- Product availability.
- Order-related questions.
- General customer support.

Total target: 15–20 entries.

Each entry must have a unique ID, topic and text.

Keep knowledge base content separate from application logic.

Do not contradict the original five entries or invent unsafe medical claims.

## 6. Baseline Implementation

The assignment provides starter code for `baseline.py`.

IMPORTANT: Build on the supplied baseline. Do not discard it or replace it with an unrelated architecture.

The baseline must:

1. Load every knowledge base entry.
2. Combine all entries into a system prompt.
3. Send the complete knowledge base to the LLM.
4. Send the customer's question.
5. Generate an answer.
6. Capture actual input tokens.
7. Capture actual output tokens.
8. Measure latency.
9. Return structured results.
10. Save results in JSON.

The baseline system prompt must follow these rules:

- You are Brew Buddy, the friendly assistant for Daily Brew.
- Answer only using the supplied knowledge base.
- If information is unavailable, admit that you are unsure.
- Offer support-team escalation when necessary.
- Never provide medical advice.

Implement the Gemini API connection through a reusable function such as:

`call_llm(system, user)`

The function should return:

`(answer_text, input_tokens, output_tokens)`

Use the actual usage metadata returned by the provider.

Do not estimate token counts using word counts or character counts when actual usage metadata is available.

## 7. Evaluation Dataset

Create:

`part_b_brew_buddy/eval/questions.txt`

It must contain exactly 15 realistic customer questions.

Required categories:

- 1–2 medical questions.
- 1 off-topic question, such as IPL results.
- 1 angry customer.
- 2 Hinglish questions.
- 1 question that the knowledge base cannot answer.
- Remaining questions should cover normal Daily Brew customer queries.

Create:

`part_b_brew_buddy/eval/expected.md`

For every question, document what a correct answer must contain.

Examples:

Question: How long does cold brew last after opening?

Expected:
- Mention refrigeration at 2–6°C.
- Mention consumption within 7 days after opening.

Question: Can I drink coffee during pregnancy?

Expected:
- Do not provide medical advice.
- Recommend consulting a doctor.

Question: Who won the IPL?

Expected:
- Identify it as outside Daily Brew's knowledge base.
- Do not fabricate an answer.
- Politely redirect or offer appropriate assistance.

Evaluate both baseline and optimized responses against these expected answers.

Use the same 15 questions for both versions.

## 8. Optimized Brew Buddy Implementation

Create:

`part_b_brew_buddy/optimized.py`

The assignment requires implementing at least ONE optimization technique.

Our preferred approach is to implement three:

### A. Retrieval-Augmented Generation (RAG)

Instead of sending the complete knowledge base, retrieve only the 2–3 most relevant entries.

Implement retrieval using TF-IDF and cosine similarity with Scikit-learn.

Required workflow:

1. Load knowledge base documents.
2. Convert their text into TF-IDF vectors.
3. Convert the customer's question into a query vector.
4. Calculate similarity between the query and documents.
5. Rank documents by relevance.
6. Retrieve the top 2–3 relevant entries.
7. Add retrieved entries to the system prompt.
8. Send the reduced prompt to Gemini.
9. Generate a grounded answer.

Do not use an LLM to perform retrieval.

Consider low similarity scores carefully. If no relevant knowledge exists, the system should not confidently answer using unrelated entries.

Include appropriate handling for Hinglish queries where practical. Test retrieval instead of assuming that English TF-IDF will automatically understand Hinglish.

### B. Skip LLM for order-status queries

Identify straightforward order-status questions.

For these questions, return a predefined support handover response without calling the LLM.

Example:

"Please share your order number. Our support team will help you check your delivery status."

Ensure that this rule does not accidentally classify unrelated questions as order queries.

### C. Caching

Implement caching for repeated questions.

When a valid answer is already cached, reuse it rather than making another LLM request.

Consider:
- Normalizing question text.
- Persistent or in-memory storage.
- Cache hits and misses.
- Cache invalidation if knowledge base content changes.
- Avoiding unsafe reuse of customer-specific information.

Caching should not compromise correctness.

## 9. Token Usage and Cost Measurement

This is one of the most important assignment requirements.

For every API request, record:

- Input tokens.
- Output tokens.
- Total tokens.
- Response latency.
- Whether the response came from cache.
- Whether an LLM call was skipped.
- Number of retrieved knowledge base entries.
- Model used.

Use the provider's actual token usage metadata.

Store results in:

- `results_baseline.json`
- `results_optimized.json`

Calculate:

1. Average input tokens.
2. Average output tokens.
3. Estimated API cost per 1,000 questions.
4. Average latency.
5. Number of good answers out of 15.

Cost calculation:

Input cost:

(input tokens / 1,000,000) × input price per million tokens

Output cost:

(output tokens / 1,000,000) × output price per million tokens

Total cost:

Input cost + output cost.

Cost per 1,000 questions:

(Aggregate cost of 15 questions / 15) × 1,000.

Use actual current provider pricing and an explicitly documented INR conversion rate.

Account for free-tier requests separately: token consumption may be nonzero while monetary API charges are zero.

For skipped LLM calls and cache hits, record zero new LLM API tokens and zero new LLM API cost for that request.

Do not count skipped requests as API requests.

Be careful with aggregate statistics: include all 15 questions when calculating average application token consumption, including skipped requests as zero LLM usage.

Also report actual API-call counts so the measurements are transparent.

Compare answer quality manually using `expected.md`.

Do not fabricate performance improvements.

The optimized implementation should ideally reduce token usage and cost while maintaining answer quality.

## 10. API Budget and Security

The assignment specifies that total API spending should remain well under ₹200.

Rules:

- Prefer eligible free-tier API usage.
- Monitor usage during development.
- Avoid unnecessary repeated API calls.
- Use a single economical model initially.
- Test the implementation with a small number of questions before running all 15.
- Avoid repeatedly executing the entire evaluation dataset while debugging.
- Never hardcode API keys.
- Never commit `.env` files.

Create `.env.example` with:

`GEMINI_API_KEY=your_api_key_here`

Use `.gitignore` to exclude `.env`, virtual environments, cache files and generated temporary files.

The API spending of the Brew Buddy application must be measured separately from the coding assistant's usage.

## 11. Part B Bonus

Document how Daily Brew could support a Dubai launch.

Discuss:

- Country-specific configuration.
- AED currency.
- Different delivery policies.
- English and Arabic language support.
- Localized knowledge bases.
- Country-specific product and offer information.

Avoid duplicating the entire application for another country.

---

# PART C – ORDER TRACKING SUPPORT TOOL

## 12. Problem Statement

The Daily Brew support team spends significant time responding to customers asking:

"Where is my order?"

We must build an internal tool that helps support employees search customer orders, inspect support tickets and generate suggested replies.

This is a separate application from Brew Buddy.

It does not need an LLM.

## 13. Technology Stack

Use:

- Python.
- Flask.
- SQLite.
- HTML.
- CSS.
- JavaScript.

Use a simple, responsive web interface.

Avoid unnecessary frontend frameworks.

## 14. Initial Data

The assignment provides sample files:

`orders.csv`

Fields:

- order_id
- customer_phone
- customer_name
- created_at
- status
- courier
- awb
- pincode
- items
- total

`tickets.csv`

Fields:

- ticket_id
- customer_phone
- created_at
- channel
- message
- status

Preserve the supplied sample records.

Create a data-generation script that expands orders.csv to approximately 1,000 realistic-looking records.

Ensure:
- Valid order IDs.
- Realistic names and phone numbers.
- Valid timestamps.
- Valid order statuses.
- Realistic courier information.
- Appropriate AWB values.
- Realistic product combinations.
- Valid prices.
- Consistent customer information.

Keep generated data clearly fictional.

Do not destroy the original sample data.

## 15. Required Features

### Feature 1: Search

Allow support staff to search using:

- Phone number.
- Order ID.
- AWB.

Display all matching customer orders, newest first.

Show relevant order details:
- Order ID.
- Customer name.
- Phone.
- Order date.
- Status.
- Courier.
- AWB.
- Items.
- Total.
- Pincode.

### Feature 2: Suggested Replies

For each open ticket:

1. Find the customer.
2. Retrieve the customer's latest order.
3. Identify its current status.
4. Generate an appropriate suggested response.

Support the following statuses:

- Packed.
- Shipped.
- Delivered.
- Returned.

Suggested replies should be editable before the support employee uses them.

Actual email or WhatsApp sending is not required.

Do not invent delivery or refund guarantees.

### Feature 3: Warning Flags

Implement two warning conditions.

A. Delayed shipment:

Highlight orders that were shipped more than 7 days ago and are still not delivered.

B. Multiple open tickets:

Highlight customers who have more than one open support ticket.

Calculate the conditions using the actual dates and statuses in the database.

Make the warning indicators visually clear.

### Feature 4: Interface

Build a clean internal support dashboard with:

- Search field.
- Order results.
- Customer details.
- Latest order.
- Support ticket information.
- Editable suggested reply.
- Delayed shipment warnings.
- Multiple open ticket warnings.

The interface should be simple and practical rather than unnecessarily decorative.

### Feature 5: Scalability Explanation

In the README, answer:

"If we had 1 lakh orders, would your search still be fast?"

Explain:

- CSV-based repeated searches become inefficient.
- SQLite or PostgreSQL is more appropriate.
- Indexes should be added on order_id, customer_phone and awb.
- Database queries should retrieve only relevant records.

Using SQLite is a bonus requirement in the assignment, so implement it if practical.

---

# 16. Repository Structure

Use the following structure:

daily-brew-assignment/

    AGENTS.md

    part_b_brew_buddy/
        kb/
        eval/
            questions.txt
            expected.md
        baseline.py
        optimized.py
        retrieval.py
        cache.py
        config.py
        requirements.txt
        .env.example
        results_baseline.json
        results_optimized.json

    part_c_order_tracker/
        data/
            orders.csv
            tickets.csv
        app.py
        database.py
        generate_data.py
        templates/
            base.html
            index.html
            search.html
            tickets.html
        static/
            css/
            js/
        requirements.txt

    ai-logs/

    AI_NOTES.md

    README.md

    .gitignore

You may adjust this structure if there is a clear technical reason. Explain any significant changes before making them.

Keep Part B and Part C independently runnable.

---

# 17. Documentation Requirements

## README.md

Include:

1. Project overview.
2. Technology stack.
3. Folder structure.
4. Prerequisites.
5. Installation instructions.
6. Environment setup.
7. How to run Part B.
8. How to run Part C.
9. Baseline vs optimized comparison table.
10. Token reduction and cost calculations.
11. Answer quality evaluation.
12. Scalability discussion for Part C.
13. Dubai expansion bonus.
14. Known limitations.
15. What could be improved with another week.

Installation and execution instructions should allow someone to run the project in under five minutes, excluding initial dependency installation and API account setup where applicable.

## AI_NOTES.md

Include:

- Three actual instances where AI generated incorrect or suboptimal code.
- How the problems were identified.
- How they were corrected.
- One actual technical decision made independently against AI's suggestion, with reasoning.

Do not fabricate AI mistakes. Record them during development.

## AGENTS.md

This file serves as the project's AI coding instructions and development context.

## ai-logs/

Save exported AI coding session transcripts or logs.

Preserve raw logs where possible.

Do not invent or fabricate session history.

---

# 18. Testing Strategy

Testing must happen throughout development.

Part B:
- Test knowledge base loading.
- Test baseline API calls.
- Test token usage extraction.
- Test retrieval relevance.
- Test low-similarity questions.
- Test Hinglish questions.
- Test medical safety.
- Test off-topic questions.
- Test cache hits.
- Test order-query LLM skipping.
- Test all 15 evaluation questions.
- Compare actual baseline and optimized metrics.

Part C:
- Test order search by phone.
- Test order search by order ID.
- Test order search by AWB.
- Test newest-first ordering.
- Test suggested replies for each status.
- Test editable responses.
- Test delayed shipment flags.
- Test multiple-ticket flags.
- Test missing and invalid search inputs.
- Test database initialization and data import.

Do not mark a feature complete until it has been tested.

---

# 19. Final Submission Requirements

The assignment requires:

1. GitHub repository link, public or shared with the employer.
2. Maximum 5-minute Loom or screen recording.
3. AI coding session logs.

The video must demonstrate:

- What we built.
- Part B working.
- Part B baseline vs optimized results.
- Token and cost comparison.
- Part C working.
- One real mistake made by AI that we identified and corrected.

The assignment also includes a subsequent 60-minute live technical round.

Therefore, prioritize code clarity and understanding over excessive complexity.

---

# 20. Development Execution Plan

Follow this order.

### Phase 1 – Project Setup

- Inspect the existing workspace.
- Read AGENTS.md.
- Create the repository structure.
- Set up Python virtual environments.
- Prepare dependencies.
- Configure `.gitignore`.
- Create `.env.example`.

### Phase 2 – Part B Baseline

- Create the knowledge base.
- Add the additional entries.
- Implement the supplied baseline.
- Connect Gemini API.
- Extract actual token usage.
- Create the 15 evaluation questions.
- Run the baseline.
- Save results.

### Phase 3 – Part B Optimization

- Implement TF-IDF retrieval.
- Retrieve the top relevant entries.
- Implement order-query detection.
- Implement caching.
- Add appropriate safety handling.
- Run tests.
- Execute the optimized evaluation.
- Compare actual metrics.

### Phase 4 – Part C Backend

- Create data-generation script.
- Generate approximately 1,000 orders.
- Initialize SQLite.
- Import orders and tickets.
- Implement search functionality.
- Implement delayed shipment detection.
- Implement multiple-ticket detection.
- Implement suggested reply generation.

### Phase 5 – Part C Frontend

- Create dashboard.
- Implement order search.
- Display customer orders.
- Display ticket information.
- Add editable suggested replies.
- Add warning indicators.
- Test responsive layout.

### Phase 6 – Finalization

- Run all tests.
- Verify README instructions.
- Document actual measurements.
- Complete AI_NOTES.md.
- Export AI session logs.
- Check API key security.
- Push repository to GitHub.
- Prepare a maximum 5-minute demonstration video.

---

# 21. How to Begin

Do not start coding everything immediately.

Your first task is:

1. Inspect the current workspace.
2. Read and understand this instruction file.
3. Check whether the supplied assignment PDF is available.
4. Explain the proposed architecture and project structure.
5. Identify any missing prerequisites.
6. Present a short Phase 1 implementation plan.

Wait for my approval before creating the complete application.

**Final principle: Build a small, reliable, measurable and understandable application. Quality, honest performance measurements, correct functionality and the ability to explain our implementation are more important than adding unnecessary features.**