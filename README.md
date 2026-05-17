# Smart Financial Assistant 💳

A grounded, production-quality full-stack take-home: a chat assistant that
reasons about a small catalogue of financial products (Travel Credit Card,
Cashback Credit Card, Personal Loan) **without hallucinating**.

The defining design choice: **the backend is the source of truth; the LLM only
understands language and writes the reply.** Eligibility, missing-field
detection, product lookup, and out-of-scope policy are all deterministic Python
— never decided by the model.

---

## Table of contents

- [Architecture overview](#architecture-overview)
- [AI orchestration design](#ai-orchestration-design)
- [Prompt-engineering strategy](#prompt-engineering-strategy)
- [Memory design](#memory-design)
- [API contract](#api-contract)
- [Project structure](#project-structure)
- [Setup — free LLM key](#setup--free-llm-key)
- [Run locally (without Docker)](#run-locally-without-docker)
- [Run with Docker (one command)](#run-with-docker-one-command)
- [Example curl requests](#example-curl-requests)
- [Tests](#tests)
- [Screenshots](#screenshots)
- [Assumptions](#assumptions)
- [Known limitations](#known-limitations)
- [Future improvements](#future-improvements)
- [AI tooling disclosure](#ai-tooling-disclosure)

---

## Architecture overview

```
┌──────────────┐      POST /chat       ┌──────────────────────────────────────┐
│  React UI    │  ───────────────────▶ │            FastAPI backend           │
│ (Vite + TS)  │  ◀── ChatResponse ─── │                                      │
└──────────────┘                       │ ┌──────────────┐  ┌────────────────┐ │
                                       │ │ ChatService  │─▶│ IntentService  │ │
                                       │ │ (orchestr.)  │  │   (LLM #1)     │ │
                                       │ └─────┬────────┘  └────────────────┘ │
                                       │       │           ┌────────────────┐ │
                                       │       ├──────────▶│ MemoryService  │ │
                                       │       │           │ (per-user dict)│ │
                                       │       │           └────────────────┘ │
                                       │       │           ┌────────────────┐ │
                                       │       ├──────────▶│ ProductService │ │
                                       │       │           └────────────────┘ │
                                       │       │           ┌────────────────┐ │
                                       │       ├──────────▶│ Eligibility    │ │
                                       │       │           │ Service (pure) │ │
                                       │       │           └────────────────┘ │
                                       │       │           ┌────────────────┐ │
                                       │       └──────────▶│ ResponseService│ │
                                       │                   │   (LLM #2)     │ │
                                       │                   └────────────────┘ │
                                       │                                      │
                                       │   LLM provider (swappable):          │
                                       │   Groq · Gemini · …  (BaseLLMProvider)│
                                       └──────────────────────────────────────┘
```

### Why backend controls truth

LLMs are great at language but unreliable at arithmetic, policy enforcement,
and "did this user really meet criterion X?" Letting the model decide
eligibility leads to silent hallucinations (e.g. confidently approving a user
whose income is ₹20,000 for a card requiring ₹50,000).

So we split the work crisply:

| Concern                                | Owner          |
| -------------------------------------- | -------------- |
| Catalogue facts (fees, benefits, etc.) | **Backend**    |
| Eligibility math                       | **Backend**    |
| Required / missing fields              | **Backend**    |
| Out-of-scope policy                    | **Backend**    |
| Per-user memory                        | **Backend**    |
| Understanding user intent              | LLM (#1)       |
| Extracting slots from free text        | LLM (#1)       |
| Writing a friendly natural reply       | LLM (#2)       |

The response LLM only sees a **`FACTS`** block built by the backend and is
explicitly forbidden from contradicting it, inventing products, or stepping
outside the allowed list.

---

## AI orchestration design

Each `POST /chat` flows through `ChatService.handle`:

1. **Load profile** — `memory_service.get_profile(user_id)`.
2. **LLM call #1 (intent + slot extraction)** — `IntentService` asks the model
   to emit a strict JSON object (`intent`, `products`, `user_attributes`). The
   output is parsed and validated by `IntentExtraction` (Pydantic). Invalid
   intents fall back to `other`.
3. **Merge memory** — only non-null attributes are written; latest non-null
   value wins.
4. **Deterministic resolution** —
   * resolve referenced products (catalogue lookup),
   * compute eligibility per product (pure Python),
   * aggregate missing required fields,
   * short-circuit out-of-scope.
5. **Build the `FACTS` payload** — the only ground truth the response LLM may
   use. Includes `products_allowed`, `products_in_focus`, `eligibility_results`,
   `missing_fields`, `requires_more_info`, `out_of_scope`.
6. **LLM call #2 (natural language)** — `ResponseService` produces the reply.
   On *any* LLM failure (network error, parse error, rate-limit) we fall back
   to a deterministic, factually-correct reply generated from the same facts.
7. **Return** a structured `ChatResponse` (reply + `matched_products` +
   `requires_more_info` + `missing_fields`).

This design means: **a wrong LLM output cannot create a wrong eligibility
decision.** The worst the model can do is phrase the truth awkwardly.

---

## Prompt-engineering strategy

Two distinct prompts live in [`backend/app/llm/prompts.py`](backend/app/llm/prompts.py):

### Prompt 1 — `INTENT_SYSTEM_PROMPT`

- Asks for **JSON only** (`response_format=json_object` on Groq).
- Pins the closed set of valid intents and product ids.
- Defines how to coerce units: "60k" → 60000, "1.2 lakh" → 120000.
- Forbids guessing missing attributes — must emit `null`.
- Classifies stocks/crypto/taxes/mortgages/etc. as `out_of_scope`.
- `temperature=0` for determinism.

The output is post-processed by `IntentService._strip_to_json` (strips
markdown fences if the model leaks any) and then `Pydantic.model_validate`
guarantees the shape before downstream code sees it.

### Prompt 2 — `RESPONSE_SYSTEM_PROMPT`

- The LLM receives a `FACTS` JSON block and is told it is **the only truth**.
- Hard rules: never invent products/fees/benefits/eligibility numbers, only
  ask for fields listed in `missing_fields`, decline out-of-scope politely
  with a fixed redirect, keep replies short, plain Markdown only.
- `temperature=0.2` — small amount of variation for natural phrasing.

If the LLM ever drifts, the deterministic fallback reply
(`ChatService._fallback_reply`) still produces a factually-correct answer.

---

## Memory design

```python
# backend/app/memory/store.py
memory_store = {
    "user_123": {"age": 26, "monthly_income": 60000, "credit_score": 720},
    "alice":    {"age": 30, "monthly_income": 80000, "credit_score": 750},
}
```

- **Thread-safe** in-memory dict (`threading.RLock`).
- Strictly **keyed by `user_id`** — no cross-user leakage (see test
  `test_memory_is_isolated_per_user`).
- Merge rule: **latest non-null value wins**; explicit nulls never overwrite a
  remembered value (so noisy LLM extractions can't forget facts).
- A `POST /reset/{user_id}` endpoint clears one user's memory; the frontend's
  **Reset** button uses it.

No persistence — per the assignment, restarting the process clears memory.

---

## API contract

### `POST /chat`

**Request**
```json
{ "user_id": "user_123", "message": "Am I eligible for a personal loan?" }
```

**Response**
```json
{
  "reply": "To help further, could you share your monthly_income, credit_score?",
  "matched_products": [],
  "requires_more_info": true,
  "missing_fields": ["monthly_income", "credit_score"]
}
```

### Other endpoints

| Method | Path                | Purpose                              |
| ------ | ------------------- | ------------------------------------ |
| GET    | `/health`           | Liveness probe → `{"status":"ok"}`   |
| GET    | `/`                 | Service banner                        |
| POST   | `/reset/{user_id}`  | Clear a user's in-memory profile     |
| GET    | `/docs`             | Auto-generated OpenAPI / Swagger UI  |

---

## Project structure

```
smart-financial-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app + middleware
│   │   ├── config/settings.py       # Pydantic settings (env)
│   │   ├── routes/                  # chat.py, health.py
│   │   ├── services/                # chat / eligibility / product / memory / intent / response
│   │   ├── llm/                     # base · groq · gemini · factory · prompts
│   │   ├── memory/store.py          # thread-safe in-memory KV store
│   │   ├── data/products.py         # hard-coded catalogue
│   │   ├── models/                  # api_models · llm_models · product_models
│   │   └── utils/                   # logger · validators
│   ├── tests/                       # conftest (FakeLLMProvider) + 12 integration tests
│   ├── requirements.txt
│   ├── Dockerfile
│   └── pytest.ini
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/              # Header · MessageList · MessageBubble · DebugPanel · Composer · TypingIndicator
│   │   ├── hooks/useChat.ts         # send / reset / switch-user
│   │   ├── services/api.ts          # fetch wrapper
│   │   ├── store/chatStore.ts       # localStorage persistence
│   │   ├── types/                   # ChatRequest, ChatResponse, ChatMessage
│   │   └── utils/                   # constants · id helpers
│   ├── index.html · vite.config.ts · tailwind.config.js · postcss.config.js
│   ├── tsconfig.json · package.json
│   ├── Dockerfile · nginx.conf
│
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Setup — free LLM key

The system supports two free providers; pick one.

### Option A · Groq (recommended)

1. Go to **<https://console.groq.com>** and sign in (free).
2. Open **API Keys → Create API Key**, copy the value.
3. Put it in your `.env`:

   ```
   LLM_PROVIDER=groq
   MODEL_NAME=llama-3.3-70b-versatile
   GROQ_API_KEY=gsk_...
   ```

### Option B · Google Gemini

1. Visit **<https://aistudio.google.com/app/apikey>** and create a free key.
2. Configure `.env`:

   ```
   LLM_PROVIDER=gemini
   MODEL_NAME=gemini-1.5-flash
   GEMINI_API_KEY=...
   ```

Copy `.env.example` to `.env` first:

```bash
cp .env.example .env       # macOS/Linux
copy .env.example .env     # Windows
```

---

## Run locally (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Unix:     source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Visit <http://localhost:8000/docs>.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit <http://localhost:5173>.

> The frontend reads `VITE_API_BASE_URL` (default `http://localhost:8000`). To
> override, create `frontend/.env.local` with `VITE_API_BASE_URL=http://...`.

---

## Run with Docker (one command)

From the repo root:

```bash
docker compose up --build
```

- Backend → <http://localhost:8000>
- Frontend → <http://localhost:5173>
- Stop with `Ctrl-C` and `docker compose down`.

Compose reads variables from `.env` automatically — make sure
`GROQ_API_KEY` (or `GEMINI_API_KEY`) is set there.

---

## Example curl requests

```bash
# 1. Recommendation with full profile
curl -s http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id":"u1","message":"I am 28, earn 60000, credit score 720. Recommend a card."}' | jq

# 2. Eligibility with missing info
curl -s http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id":"u2","message":"Am I eligible for a personal loan?"}' | jq

# 3. Multi-turn memory (same user_id)
curl -s -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"user_id":"u3","message":"I am 30"}'
curl -s -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"user_id":"u3","message":"My income is 70000"}'
curl -s -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"user_id":"u3","message":"Am I eligible?"}'

# 4. Out-of-scope
curl -s http://localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"user_id":"u4","message":"Should I buy Bitcoin?"}' | jq

# 5. Clear a user's memory
curl -s -X POST http://localhost:8000/reset/u3
```

---

## Tests

The backend has a `pytest` suite of **12 integration tests** that hit the
real FastAPI app via `TestClient` and a fully deterministic `FakeLLMProvider`
(no network calls). Run them:

```bash
cd backend
pytest -v
```

Covered scenarios:

| # | Test                                                              | Requirement                |
| - | ----------------------------------------------------------------- | -------------------------- |
| 1 | `test_recommendation_with_full_profile_matches_eligible_products` | Product suggestion         |
| 2 | `test_eligibility_check_requests_only_missing_fields`             | Eligibility w/ missing info|
| 3 | `test_multi_turn_memory_accumulates_profile`                      | Multi-turn memory          |
| 4 | `test_negative_eligibility_for_travel_card_low_income`            | Negative eligibility       |
| 5 | `test_negative_eligibility_for_personal_loan_low_score`           | Negative eligibility (loan)|
| 6 | `test_product_comparison_returns_only_catalogue_products`         | Product comparison         |
| 7 | `test_fee_lookup_grounded_in_catalogue`                           | Fee lookup                 |
| 8 | `test_out_of_scope_question_is_politely_declined`                 | Out-of-scope rejection     |
| 9 | `test_memory_is_isolated_per_user`                                | Per-user memory isolation  |
|10 | `test_health_endpoint`                                            | Health probe               |
|11 | `test_reset_endpoint_clears_memory`                               | Reset endpoint             |
|12 | `test_invalid_payload_is_rejected`                                | Input validation           |

---

## Screenshots

> Add screenshots here after running the app. Suggested shots:
>
> - `docs/screenshot-empty.png` — empty state with suggestion chips.
> - `docs/screenshot-chat.png` — a multi-turn eligibility conversation.
> - `docs/screenshot-debug.png` — the expanded Debug panel showing the raw
>   `ChatResponse` JSON.

---

## Assumptions

- The product catalogue is fixed; "Travel Credit Card", "Cashback Credit
  Card" and "Personal Loan" are the only products the assistant may discuss.
- "Latest non-null value wins" is the right merge rule for user attributes —
  if the user says "actually my income is 90k now", we trust them.
- The intent-extraction LLM may occasionally misclassify; the safe defaults
  (`intent="other"`, empty products, no slot updates) keep the system honest.
- Monetary values from the user are in INR; the catalogue thresholds are in
  INR (₹). The frontend treats integers as raw rupees (no symbol parsing).
- In-memory persistence is acceptable per the assignment; restarting the
  backend wipes user memory.

## Known limitations

- **No long-term persistence** (no database). A pluggable `MemoryStore`
  interface would make a Redis/Postgres-backed adapter trivial.
- **No conversation history is sent to the LLM** — we deliberately rely on
  the structured `memory_store` instead, which is more reliable and cheaper.
  This means the model cannot remember free-text context like "I mentioned
  earlier that I'm a salaried employee". For this assignment, the structured
  attributes (age / income / credit score) are sufficient.
- **No streaming responses** — replies are returned as a single JSON payload.
- **No rate limiting / auth** — would be required for any public deployment.
- **`FakeLLMProvider`** is used only in tests; you still need a real key to
  run the live system.

## Future improvements

- Server-Sent Events for streaming model output.
- Pluggable storage (Redis) behind the `MemoryStore` interface.
- Per-product disclosure text + T&C citations.
- Add an LLM-as-judge regression suite that scores responses against the
  `FACTS` payload to detect grounding drift over time.
- Internationalisation (currency formatting, locale-aware income parsing).
- Frontend: optimistic UI, in-flight cancellation button, message editing.

---

## AI tooling disclosure

This project was built with assistance from GitHub Copilot (Claude). All
architecture decisions, prompt designs, eligibility logic, tests, and the
"backend-owns-truth" grounding pattern were specified by the author; the AI
was used to accelerate implementation and to review for consistency. Every
file was reviewed before commit, and the entire backend test suite (12 tests)
runs and passes locally.

No customer data, secrets, or proprietary code was provided to the model
during development.
