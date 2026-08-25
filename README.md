# Pathwise — AI-Powered Personalized Learning Path Recommender

An intelligent learning assistant that turns a learner's natural-language career
goal into a personalized, explainable, adaptive learning roadmap — built with a
hybrid recommendation engine (embeddings + deterministic rules), not a single
LLM prompt.

---

## 1. Project Overview

Pathwise takes a learner's goal ("I want to become a Machine Learning Engineer"),
understands it with Gemini, compares it against a structured skills database to
find gaps, retrieves and ranks relevant learning resources with a hybrid
recommendation engine, and arranges them into an ordered, prerequisite-respecting
roadmap. As the learner completes resources, takes assessments, and gives
feedback, the system adapts future recommendations.

## 2. Features

- **Authentication** — register/login/logout with JWT, hashed passwords, protected routes
- **Learner profile** — experience level, goal, interests, learning style, weekly hours
- **Conversational AI assistant** — goal extraction from free text + a chat interface for questions like "What should I learn today?" or "I only have 5 hours this week, modify my plan"
- **Structured skill system** — 31 seeded skills with prerequisite chains, stored in PostgreSQL (not a graph DB)
- **Skill gap analysis** — deterministic comparison of a learner's skills against goal requirements
- **Hybrid recommendation engine** — weighted multi-factor scoring (goal relevance, skill-gap relevance, prerequisite match, difficulty match, learner preference), using pgvector for fast retrieval and scikit-learn for similarity scoring
- **Personalized learning path** — ordered roadmap of milestones with status tracking
- **Explainable recommendations** — every recommendation ships with structured reasons; Gemini rephrases them into natural language but cannot invent new ones
- **Adaptive learning** — assessment scores and recommendation feedback (too easy / too hard / not useful) adjust skill proficiency and future recommendations
- **Progress tracking** — log study hours, track milestone completion
- **Dashboard** — overall progress, skill radar chart, next action, recent activity
- **Assessments** — short quizzes that feed back into skill proficiency

## 3. Architecture

```
User
  │
  ▼
React Frontend (Vite + Tailwind + Recharts)
  │  REST (JSON, JWT bearer auth)
  ▼
FastAPI Backend
  │
  ├─▶ Goal/Intent Extraction (Gemini) ──▶ validated & normalized against skills DB
  │
  ├─▶ Learner Profile (PostgreSQL)
  │
  ├─▶ Skill Gap Analysis (deterministic, skills + prerequisites tables)
  │
  ├─▶ Recommendation Engine
  │      │
  │      ├─▶ Sentence-Transformer Embeddings (local, all-MiniLM-L6-v2)
  │      ├─▶ PostgreSQL + pgvector (ANN candidate retrieval)
  │      └─▶ scikit-learn cosine similarity + weighted business rules
  │
  ├─▶ Prerequisite Ordering (topological-ish sort)
  │
  ├─▶ Personalized Learning Path (PostgreSQL)
  │
  ├─▶ Explanation Generation (Gemini rephrases backend-computed reasons only)
  │
  └─▶ React Dashboard
```

**Key architecture rule:** the LLM is never the recommendation system. Gemini is
used only for natural-language understanding (goal extraction), conversation,
and turning structured facts into readable text. All scoring, ranking, gap
analysis, and prerequisite ordering are deterministic and computed in Python
from the PostgreSQL data. If Gemini is unreachable or misconfigured, the app
falls back to rule-based goal extraction and template explanations — it never
breaks.

## 4. Database ER Diagram (text)

```
users ──1:1── learner_profiles
users ──1:N── goals
users ──1:N── user_skills ──N:1── skills
users ──1:N── completed_resources ──N:1── resources
users ──1:N── learning_paths ──1:N── learning_path_items ──N:1── resources
users ──1:N── learning_paths ──1:N── milestones
users ──1:N── progress ──N:1── learning_path_items
users ──1:N── assessment_results ──N:1── assessments ──N:1── skills
users ──1:N── recommendations ──N:1── resources
recommendations ──1:N── recommendation_feedback
users ──1:N── chat_sessions ──1:N── chat_messages

skills ──N:N── skills            (via skill_prerequisites: skill_id / prerequisite_skill_id)
resources ──N:N── skills         (via resource_skills: taught skills)
resources ──N:N── skills         (via resource_prerequisites: required skills)
```

All tables use UUID primary keys, foreign keys with `ON DELETE CASCADE` (or
`SET NULL` where appropriate), unique constraints on natural keys (e.g.
`users.email`, `(user_id, skill_id)`), and timestamps. See
`database/migrations/001_init.sql` for the full DDL, including pgvector
`ivfflat` indexes on `skills.embedding` and `resources.embedding`.

## 5. Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Recharts, React Router, Axios |
| Backend | Python 3.11, FastAPI, Pydantic v2 |
| Database | PostgreSQL 16 |
| Vector search | pgvector extension |
| LLM | Google Gemini API (`gemini-1.5-flash` by default) |
| Embeddings | Hugging Face Sentence Transformers (`all-MiniLM-L6-v2`, local, free) |
| Recommendation engine | scikit-learn (cosine similarity) + custom weighted scoring |
| Auth | JWT (python-jose) + bcrypt password hashing |
| Dev/Deploy | Docker, Docker Compose, Git |

**One deliberate deviation from the brief:** the frontend uses **Vite** instead
of Create React App. CRA is deprecated and no longer maintained; Vite is the
standard modern tool for React + JavaScript projects and required no other
changes to the specified stack (still plain React + JavaScript + Tailwind).

## 6. Folder Structure

```
personalized-learning/
├── frontend/                  React + Vite + Tailwind + Recharts
│   ├── src/
│   │   ├── components/        Navbar, Sidebar, cards, charts, chat, UI states
│   │   ├── pages/              Login, Register, Dashboard, Profile, Goal, ...
│   │   ├── context/             AuthContext
│   │   ├── services/            api.js (axios), resources.js (endpoint calls)
│   │   ├── hooks/, utils/       (reserved for future use)
│   │   └── tests/                Vitest component tests
│   ├── package.json, vite.config.js, tailwind.config.js
│   └── Dockerfile
│
├── backend/                   FastAPI application
│   ├── app/
│   │   ├── api/                 auth, profile, skills, goals, recommendations,
│   │   │                        learning_path, progress, chat, assessments
│   │   ├── core/                 config, database, security, deps
│   │   ├── models/                SQLAlchemy ORM models (1 file per domain)
│   │   ├── schemas/               Pydantic request/response schemas
│   │   ├── services/              skill_gap_service, learning_path_service, adaptive_service
│   │   ├── recommender/           engine.py — the hybrid scoring engine
│   │   ├── embeddings/            embedder.py — local Sentence-Transformers wrapper
│   │   ├── ai/                    gemini_client, goal_extraction, explanation, chat_assistant
│   │   ├── seed.py                idempotent DB seed script
│   │   └── main.py                FastAPI app + routers + error handling
│   ├── tests/                    pytest unit + integration tests
│   ├── requirements.txt, Dockerfile, pytest.ini
│
├── database/
│   ├── migrations/001_init.sql   full schema (tables, indexes, pgvector)
│   └── seed/                     skills_data.py, resources_data.py, assessments_data.py
│
├── docker-compose.yml
├── .env.example
└── README.md
```

## 7. Installation

### Prerequisites
- Docker + Docker Compose (recommended — see §10)
- Or, for manual local dev: Python 3.11+, Node.js 20+, PostgreSQL 16 with the `pgvector` extension available

### Clone & configure
```bash
cd personalized-learning
cp .env.example .env
# Optionally add your Gemini API key to .env (GEMINI_API_KEY=...)
# Get one free at https://aistudio.google.com/app/apikey
# The app works without it — it falls back to deterministic goal parsing
# and template explanations — but Gemini makes the assistant much better.
```

## 8. Environment Variables

See `.env.example` at the project root. Key variables:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | Secret for signing JWTs — **change in production** |
| `GEMINI_API_KEY` | Optional; enables real NLU/chat/explanations. **Never sent to the frontend.** |
| `EMBEDDING_MODEL` | Hugging Face model id for local embeddings |
| `VITE_API_URL` | Frontend's base URL for the backend API |

## 9. Database Setup

The schema lives in `database/migrations/001_init.sql` and is automatically
applied by the official Postgres image's `docker-entrypoint-initdb.d`
mechanism the first time the `postgres` container starts with a fresh volume.

Seed data (31 skills, 50 resources, prerequisites, assessments) is inserted
by `python -m app.seed`, which the backend container runs automatically on
startup (see the `command:` in `docker-compose.yml`). It is idempotent — safe
to re-run.

## 10. Running Locally (Docker Compose — recommended)

```bash
docker compose up --build
```

This starts:
- `postgres` — PostgreSQL 16 with pgvector (`pgvector/pgvector:pg16` image), schema auto-applied
- `backend` — FastAPI on http://localhost:8000 (seeds the DB, then serves the API; interactive docs at `/docs`)
- `frontend` — React app on http://localhost:3000

First boot takes a few minutes (downloading the sentence-transformer model
during the backend image build, and installing frontend dependencies). After
that, `docker compose up` is fast.

To reset all data: `docker compose down -v` (removes the Postgres volume).

## 11. Running Locally (manual, without Docker)

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql://learning_user:learning_pass@localhost:5432/learning_db
# Apply database/migrations/001_init.sql to your Postgres instance first
python -m app.seed
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## 12. API Documentation

Interactive Swagger docs are auto-generated at `http://localhost:8000/docs`
once the backend is running. Summary of endpoints:

```
POST   /api/auth/register
POST   /api/auth/login
GET    /api/auth/me

GET    /api/profile
PUT    /api/profile

POST   /api/goals                     (AI goal extraction, validated)
GET    /api/goals

GET    /api/skills
GET    /api/skills/{id}
GET    /api/profile/skills
PUT    /api/profile/skills
GET    /api/skills/gap-analysis/me

POST   /api/recommendations/generate
GET    /api/recommendations
POST   /api/recommendations/{id}/feedback

POST   /api/learning-path/generate
GET    /api/learning-path
PUT    /api/learning-path/items/{id}

GET    /api/progress
POST   /api/progress
PUT    /api/progress/{id}

POST   /api/chat
GET    /api/chat/history

GET    /api/assessments
POST   /api/assessments/{id}/submit

GET    /api/health
```

All routes except `/api/auth/*`, `/api/skills`, `/api/skills/{id}`,
`/api/assessments`, and `/api/health` require a `Authorization: Bearer <token>`
header.

## 13. AI Architecture

Three narrow, purpose-built Gemini integrations, each with a deterministic
fallback so the app never breaks without an API key:

1. **Goal extraction** (`app/ai/goal_extraction.py`) — Gemini turns free text
   into `{goal, experience_level, current_skills, interests, weekly_hours}`.
   The result is **never trusted directly**: `goal` is matched against the
   fixed list of known career goals, `current_skills` is matched against the
   real skills table (exact or substring match), and numeric fields are
   clamped to sane ranges. If Gemini is unavailable, a simple keyword-based
   fallback runs instead.
2. **Explanation generation** (`app/ai/explanation.py`) — Gemini rephrases a
   list of backend-computed reasons into 2-3 friendly sentences. It is
   explicitly instructed not to invent reasons, and a template fallback is
   used if Gemini fails.
3. **Conversational assistant** (`app/ai/chat_assistant.py`) — builds a
   context string from the learner's goal, skill gaps, and active learning
   path (only what's needed — not their full profile or raw DB rows), then
   asks Gemini to answer using only that context. A couple of intents
   ("how close am I to my goal") are answered deterministically for
   reliability; everything else goes to Gemini with a context-dump fallback.

## 14. Recommendation Algorithm

```
Recommendation Score =
    0.35 × Goal Relevance        (cosine similarity: goal+gap embedding vs. resource embedding)
  + 0.25 × Skill Gap Relevance   (1.0 if resource teaches a missing skill, else 0.0)
  + 0.20 × Prerequisite Match    (fraction of resource's required skills the learner already has)
  + 0.10 × Difficulty Match      (1.0 same level, 0.5 one level off, 0.1 two levels off)
  + 0.10 × Learner Preference    (interest keyword match × feedback-based penalty)
```

Pipeline: pgvector's `<=>` cosine-distance operator retrieves the top ~60
candidate resources fast (ANN search), already-completed resources are
filtered out, then every remaining candidate is scored with the formula above
using scikit-learn's `cosine_similarity` for the embedding component and
explicit rules for the rest. The top N are returned, each carrying a list of
structured, factual reasons (e.g. "Fills your skill gap in Probability").

## 15. Embedding Architecture

- Model: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions), downloaded
  once at Docker build time — fully local and free, no paid embedding API.
- Embedded at seed time: every skill's description and every resource's
  title + description.
- Embedded at request time: the learner's goal + missing-skill list, used as
  the recommendation query vector.
- Stored in PostgreSQL via the `pgvector` extension (`vector(384)` columns),
  with `ivfflat` cosine-distance indexes for fast approximate nearest-neighbor
  search.

## 16. Sample User Flow

```
Register → Create profile → Go to "Goal" page → describe goal in plain English
  → Gemini extracts {goal, level, skills, hours} → validated against skills DB
  → Profile + user_skills updated → Learning path auto-generated
  → Dashboard shows roadmap, skill radar, next action
  → Learner opens a resource, marks it complete
  → Learner takes a related assessment → score updates skill proficiency
  → Learner regenerates recommendations → engine reflects new proficiency
  → Learner gives feedback ("too easy") on a recommendation
  → Future recommendations for that resource type adjust accordingly
  → Learner asks the chat assistant "How close am I to my goal?"
```

## 17. Testing

**Backend** (`backend/tests/`, run with `pytest` from `backend/`):
- `test_security.py` — password hashing, JWT round-trip
- `test_goal_extraction.py` — goal normalization and deterministic fallback logic
- `test_recommendation_logic.py` — difficulty-match scoring, goal→skills mapping completeness
- `test_integration_recommendations.py` — against a real seeded Postgres+pgvector DB (auto-skipped if the DB isn't reachable): skill gap shape, completed resources are never re-recommended, higher proficiency closes the gap

Run backend tests:
```bash
cd backend
pytest                      # unit tests only, works without a DB
# or, with the DB running (docker compose up -d postgres && python -m app.seed):
pytest -v
```

**Frontend** (`frontend/src/tests/`, run with `npm test`):
- `ProgressBar.test.jsx` — percentage rendering, clamping, label visibility

## 18. Future Improvements

- Multi-goal support (learners tracking more than one active path)
- Spaced-repetition scheduling for assessments
- Richer collaborative-filtering signal (recommendations informed by similar learners), layered on top of the current content-based engine
- Streaming chat responses
- Email/notification reminders based on weekly-hours pacing
- Admin tooling for curating the resource catalog instead of static seed data
- Rate limiting on `/api/recommendations/generate` and `/api/chat` (noted as a stretch goal in the architecture; not yet implemented in this MVP)
