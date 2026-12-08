# Industry-Standard Monorepo Folder Structure

A clean, scalable structure for a **FastAPI + React (Vite) + Supabase** full-stack monorepo without API versioning.

## Directory Layout

```text
project-root/
├── .github/
│   └── workflows/               # CI/CD pipelines (lint, test, deploy)
├── backend/
│   ├── api/
│   │   └── index.py             # Vercel serverless entrypoint (keep only if deploying to Vercel)
│   ├── app/
│   │   ├── core/                # App-wide configuration & setup
│   │   │   ├── config.py        # Pydantic BaseSettings & env vars
│   │   │   └── database.py      # DB/Supabase client initialization
│   │   ├── models/              # Database / ORM models
│   │   ├── routers/             # API endpoints (evaluator, matcher, portfolio, profiles, proposal)
│   │   ├── schemas/             # Pydantic request/response validation schemas
│   │   ├── services/            # Pure business logic (decision, embedding, evaluation, llm_client, etc.)
│   │   └── main.py              # FastAPI app instance & middleware
│   ├── scripts/                 # Standalone operational & one-off scripts
│   │   └── seed_portfolio_projects.py
│   ├── tests/                   # Pytest unit & integration tests
│   │   ├── conftest.py
│   │   └── test_services/
│   ├── .dockerignore
│   ├── .env.example
│   ├── .vercelignore
│   ├── Dockerfile
│   ├── requirements.txt
│   └── vercel.json
├── frontend/
│   ├── public/                  # Static assets (favicons, robots.txt)
│   ├── src/
│   │   ├── assets/              # Images, fonts, icons
│   │   ├── components/
│   │   │   ├── common/          # Reusable UI primitives (Button, Modal, Loader)
│   │   │   └── features/        # Domain-specific components (DecisionCard.jsx)
│   │   ├── hooks/               # Custom React hooks (useProfiles, useMatcher)
│   │   ├── layouts/             # Page wrappers (Navbar, Sidebar, MainLayout)
│   │   ├── pages/               # Route views (FollowUpPage, HealthPage, MatcherPage, etc.)
│   │   ├── services/            # API client & endpoint wrappers (api.js)
│   │   ├── utils/               # Formatters, constants, helpers
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── .dockerignore
│   ├── .env.example
│   ├── Dockerfile
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   └── vite.config.js
├── supabase/
│   ├── migrations/              # Versioned SQL migrations (replaces backend/supabase_schema.sql)
│   ├── seed.sql                 # Database seed data
│   └── config.toml
├── .gitignore
├── docker-compose.yml           # Local multi-container orchestration (backend + frontend)
└── README.md
```

---

## Cleanup & Refactoring Checklist

### 1. Root Directory Cleanup
- [ ] Delete `ProfilesPage-current.jsx` (use Git branches/commits instead of `-current` file backups).
- [ ] Delete root `package-lock.json` and `requirements.txt` (keep Node dependencies in `frontend/` and Python dependencies in `backend/`).
- [ ] Move `run_backend.py` into `backend/` or replace it with `uvicorn app.main:app --reload`.

### 2. Backend Reorganization
- [ ] **Resolve duplicate `decision.py`:** Merge logic into `backend/app/services/decision_service.py` and delete `backend/decision.py`.
- [ ] **Move core configs:** Relocate `config.py` and `database.py` into `backend/app/core/`.
- [ ] **Separate Models & Schemas:** Split `models.py` into `backend/app/models/` (DB tables) and `backend/app/schemas/` (Pydantic payloads).
- [ ] **Relocate operational scripts:** Move `seed_portfolio_projects.py` to `backend/scripts/`.
- [ ] **Remove temp/cache artifacts:** Delete `tmp_check_models.py` and add `local_portfolio_cache.json` to `.gitignore`.

### 3. Supabase Consolidation
- [ ] Move `backend/supabase_schema.sql` into `supabase/migrations/`.