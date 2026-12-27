# FieldFlow

**Voice-first maintenance management for field technicians.**
A technician taps the mic and describes a problem in plain words. FieldFlow asks for whatever is missing,
checks the equipment record, pulls up the right troubleshooting guide, and, once the technician
confirms, files a structured maintenance ticket in PostgreSQL. (Example below is illustrative.)

```
Tech:      The water pump on the third floor is making a loud noise.
FieldFlow: I can log that. Is the pump still running?
Tech:      Yes, but the vibration's getting worse.
FieldFlow: Understood. What's the equipment code on the tag?
Tech:      PUMP-301.
FieldFlow: I'll log a high priority mechanical ticket for PUMP-301: loud noise with worsening
           vibration, pump still running. Shall I go ahead?
Tech:      Yes.
FieldFlow: Done. Ticket FF-00027 is logged. The pump vibration guide says to check bearing
           temperature and coupling alignment first.
```

![Dashboard](docs/screenshots/dashboard.png)

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Quick start (Docker)](#quick-start-docker)
- [Local development](#local-development)
- [Configuration](#configuration)
- [How the voice agent works](#how-the-voice-agent-works)
- [API](#api)
- [Testing](#testing)
- [CI pipeline](#ci-pipeline)
- [Deployment](#deployment)
- [Screenshots](#screenshots)
- [Roadmap](#roadmap)

## Features

| Area | What it does |
|---|---|
| **Voice assistant** | Push-to-talk recording with a live waveform. Whisper transcription (Groq), an LLM agent with 6 backend tools, spoken replies through Kokoro-82M with a browser-speech fallback, and live progress over WebSocket. |
| **Safe tool use** | The LLM can only *request* named tools. Arguments are validated with Pydantic, permissions are checked by the same services the REST API uses, and creating or changing a ticket needs the technician's confirmation in a later turn, enforced on the backend. |
| **Tickets** | Search, filter by status/priority, details, status updates with role rules (technicians can't close tickets) |
| **Equipment** | Asset register with maintenance history per asset |
| **Knowledge base** | Troubleshooting guides with PostgreSQL full-text search (GIN index). The agent quotes them and labels its own suggestions separately. |
| **Dashboard** | Open work, high-priority count, 14-day activity chart, breakdowns |
| **Security** | Argon2 password hashing, JWT, role-based access, rate limiting, audio type/size/signature checks, no secrets in the frontend |

## Architecture

```mermaid
flowchart LR
    subgraph Browser["Browser · React + TypeScript"]
        MIC[MediaRecorder + Web Audio] --> UI[Voice assistant UI]
        UI -->|speechSynthesis fallback| SPK[Speaker]
    end

    UI -- "POST /api/voice/turn (audio)" --> API
    UI <-. "WS /api/ws/conversations/:id (live events)" .-> API

    subgraph Backend["FastAPI"]
        API[voice router] --> VAL[audio validation]
        VAL --> STT[STT provider<br/>Groq Whisper]
        STT --> AGENT[Agent loop]
        AGENT <--> LLM[LLM provider<br/>Groq, tool calling]
        AGENT --> TOOLS[Tool registry<br/>validate · authorize · confirm]
        TOOLS --> SVC[Domain services<br/>tickets · equipment · knowledge]
        AGENT --> TTS[TTS provider<br/>Kokoro-82M]
    end

    SVC --> DB[(PostgreSQL)]
    AGENT --> DB
    TTS -- "WAV (base64)" --> UI
```

**Design decisions**

- **Modules by feature, layers inside them.** Each feature in `app/modules/<name>/` has `router.py` (HTTP), `service.py`
  (business rules + transaction), `repository.py` (queries), `schemas.py` (Pydantic) and `models.py` (SQLAlchemy).
  Adding a feature means adding a folder, not touching five shared ones.
- **Services don't know about HTTP.** They raise domain errors (`NotFoundError`, `PermissionDeniedError`, ...) that a
  single handler maps to status codes. That is what lets the AI tools reuse exactly the same rules as the REST API.
- **AI vendors sit behind small interfaces** (`STTProvider`, `LLMProvider`, `TTSProvider` in `app/ai/`). Swapping Groq
  for another provider, or Kokoro for a cloud voice, means writing one class. Tests inject fakes the same way.
- **Turn-based now, streaming-ready.** Each step of the pipeline is its own function and already publishes events on a
  per-conversation WebSocket. Streaming partial transcripts or audio chunks later reuses that channel.
- **Retrieval is pluggable.** `KeywordRetriever` uses PostgreSQL full-text search; an embeddings/pgvector retriever
  can implement the same `search()` signature without changing the agent.

## Project structure

```
FieldFlow/
├── backend/
│   ├── app/
│   │   ├── main.py                 # app factory: CORS, error handlers, routers
│   │   ├── api/router.py           # mounts every module under /api
│   │   ├── core/                   # config, security (JWT/Argon2), exceptions, pagination, rate limit
│   │   ├── db/                     # declarative base, session, model registry
│   │   ├── ai/                     # stt.py, llm.py, tts.py, providers.py (swappable vendors)
│   │   └── modules/
│   │       ├── auth/               # register, login, current user, role checks
│   │       ├── users/
│   │       ├── equipment/
│   │       ├── tickets/
│   │       ├── conversations/      # sessions + message history
│   │       ├── knowledge/          # guides + retriever (full-text search)
│   │       ├── dashboard/          # aggregates
│   │       ├── assistant/          # prompts.py, tools.py, agent.py  ← the AI agent
│   │       └── voice/              # audio validation, pipeline, WebSocket events, endpoints
│   ├── alembic/                    # migrations
│   ├── scripts/                    # seed.py (demo data), create_admin.py
│   ├── tests/                      # 57 tests, AI services mocked
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/                  # Dashboard, VoiceAssistant, Tickets, Equipment, Knowledge, Settings, auth
│   │   ├── components/             # UI pieces, charts, assistant/ (mic button, message log)
│   │   ├── hooks/                  # useRecorder, useSpeech, useConversationSocket, useApi
│   │   ├── services/               # axios client + typed API calls
│   │   ├── contexts/ layouts/ types/ utils/
│   ├── nginx.conf                  # serves the SPA, proxies /api (incl. WebSockets)
│   └── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Quick start (Docker)

You need Docker and a free [Groq API key](https://console.groq.com/keys) for the AI features.

```bash
cp backend/.env.example backend/.env
# edit backend/.env: set JWT_SECRET_KEY and GROQ_API_KEY

docker compose up --build -d
docker compose exec backend python -m scripts.seed     # demo users, equipment, guides, tickets
```

| URL | |
|---|---|
| http://localhost:8080 | the app (sign in as `priya@fieldflow.dev` / `FieldFlow123`) |
| http://localhost:8000/docs | Swagger API docs |

The first spoken reply downloads the Kokoro model (~330 MB) into a Docker volume. For a smaller image
without local TTS, which uses the browser's voice instead, run `INSTALL_TTS=false docker compose up --build`.

Demo accounts (password `FieldFlow123`): `admin@fieldflow.dev` (admin), `sam@fieldflow.dev` (supervisor),
`priya@fieldflow.dev` and `diego@fieldflow.dev` (technicians).

## Local development

Requirements: Python 3.12+, Node 20+, Docker (for PostgreSQL).

```bash
# 1. Database (PostgreSQL on localhost:5433)
docker compose up -d db

# 2. Backend
cd backend
python -m venv .venv
.venv\Scripts\activate                     # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                       # set JWT_SECRET_KEY and GROQ_API_KEY
python -m alembic upgrade head
python -m scripts.seed
python -m uvicorn app.main:app --reload    # http://localhost:8000/docs

# 3. Frontend (second terminal)
cd frontend
npm install
npm run dev                                # http://localhost:5173 (proxies /api to :8000)
```

Optional local Kokoro TTS (Python 3.10–3.12 only):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-tts.txt
```

Without it, replies are spoken by the browser (`speechSynthesis`).

## Configuration

All settings come from environment variables (`backend/.env`). See [`.env.example`](backend/.env.example).

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | local Postgres on 5433 | SQLAlchemy URL (`postgresql+psycopg://...`) |
| `JWT_SECRET_KEY` | **required** | Signs access tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 480 | One shift |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated |
| `GROQ_API_KEY` | – | Enables speech-to-text and the agent |
| `GROQ_STT_MODEL` | `whisper-large-v3-turbo` | Any Groq Whisper model |
| `GROQ_LLM_MODEL` | `openai/gpt-oss-120b` | Any Groq model with tool use |
| `TTS_PROVIDER` | `kokoro` | `kokoro` or `none` |
| `KOKORO_VOICE` | `af_heart` | Kokoro voice id |
| `MAX_AUDIO_BYTES` | 10 MB | Upload limit |
| `RATE_LIMIT_ENABLED` | `true` | 10 auth / 30 voice requests per minute |

## How the voice agent works

One `POST /api/voice/turn` runs:

1. **Validate audio.** Checks the MIME type (webm/ogg/wav/mp3/m4a), the size, and the file's magic bytes, so a renamed
   executable is rejected before it reaches any AI service.
2. **Transcribe** with Groq Whisper (with a domain prompt so codes like `PUMP-301` come out right).
3. **Load memory.** Fetches the last 20 user/assistant messages of the conversation.
4. **Agent loop** (up to 5 rounds): the LLM either answers or requests tools. For each tool call the backend:
   - rejects unknown tools and invalid JSON,
   - validates arguments with a strict Pydantic model (`extra="forbid"`, enums, lengths),
   - for `create_maintenance_ticket` / `update_ticket_status`, runs a pre-check (does the equipment exist? may this user
     close tickets?), then **holds the action** and returns `confirmation_required` unless the same action was
     proposed in an *earlier* turn. The model can't skip the question by sending `confirmed=true` straight away.
     A confirmation can be used once, so a repeated call can't create a duplicate.
   - runs the handler through the normal domain services and returns the result (or the error) to the model as data.
5. **Persist.** The user message, assistant reply and every tool call/result are saved to `messages`.
6. **Speak.** Kokoro synthesizes a WAV, which is returned base64-encoded. If TTS is unavailable, the frontend speaks
   with the browser voice.

The system prompt ([prompts.py](backend/app/modules/assistant/prompts.py)) tells the model to ask one question at a time,
never invent equipment or history, read details back before acting, recommend urgent human inspection for safety
issues, and say "The *X* guide says…" for retrieved content versus "My own suggestion is…" for its own ideas.

## API

Interactive docs: **http://localhost:8000/docs**. All endpoints except register/login/health need
`Authorization: Bearer <token>`. List endpoints return `{items, total, page, size, pages}` and accept `?page=&size=`.

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/register` · `POST /api/auth/login` · `GET /api/auth/me` |
| Users | `GET /api/users` (admin) |
| Conversations | `POST /api/conversations` · `GET /api/conversations` · `GET /api/conversations/{id}` · `GET /api/conversations/{id}/messages` · `DELETE /api/conversations/{id}` |
| Voice | `POST /api/voice/transcribe` · `POST /api/voice/respond` · `POST /api/voice/synthesize` · `POST /api/voice/turn` · `WS /api/ws/conversations/{id}?token=` |
| Equipment | `POST /api/equipment` (supervisor+) · `GET /api/equipment?search=&status=&category=` · `GET /api/equipment/{id}` · `PATCH /api/equipment/{id}` (supervisor+) |
| Tickets | `POST /api/tickets` · `GET /api/tickets?search=&status=&priority=&equipment_id=` · `GET /api/tickets/{id}` · `PATCH /api/tickets/{id}` · `GET /api/tickets/number/{ticket_number}` |
| Dashboard | `GET /api/dashboard/stats` · `GET /api/dashboard/recent-tickets` · `GET /api/dashboard/maintenance-summary` |
| Knowledge | `POST /api/knowledge` (supervisor+) · `GET /api/knowledge` · `GET /api/knowledge/search?q=&equipment_code=` · `GET /api/knowledge/{id}` |

### Example requests

```bash
# Log in (OAuth2 form: the email goes in "username")
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login \
  -d "username=priya@fieldflow.dev&password=FieldFlow123" | jq -r .access_token)

# Talk to the agent with text
curl -s -X POST localhost:8000/api/voice/respond \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"text": "What is the maintenance history for HVAC-12?"}'

# One full voice turn with a recorded file
curl -s -X POST localhost:8000/api/voice/turn \
  -H "Authorization: Bearer $TOKEN" \
  -F "audio=@recording.webm;type=audio/webm" -F "conversation_id=1"

# High-priority open tickets
curl -s "localhost:8000/api/tickets?priority=high&status=open" -H "Authorization: Bearer $TOKEN"

# Search troubleshooting guides
curl -s "localhost:8000/api/knowledge/search?q=pump%20vibration" -H "Authorization: Bearer $TOKEN"
```

### More example conversations

*Illustrative. The exact wording depends on the model.*

*Troubleshooting with retrieved guidance*

```
Tech:      The standby generator failed its weekly test. What should I check?
FieldFlow: The "Standby generator fails to start" guide says to check the controller alarms first. Most
           failed starts come from a flat starter battery, low fuel, or a latched emergency stop.
           My own suggestion is to log the battery voltage before you reset anything.
           Do you want me to open a ticket for GEN-02?
```

*Permission rule*

```
Tech:      Close ticket FF-00005.
FieldFlow: I can't close tickets for you. Only a supervisor can close one after review. I can mark it
           as resolved instead. Shall I do that?
```

## Testing

```bash
cd backend
python -m pytest                 # 57 tests, in-memory SQLite, no setup
# against PostgreSQL (as CI does):
TEST_DATABASE_URL=postgresql+psycopg://fieldflow:fieldflow@localhost:5433/fieldflow_test python -m pytest
```

| File | Covers |
|---|---|
| `test_auth.py` | registration, login, hashing, invalid tokens, admin-only routes |
| `test_equipment.py` | CRUD, roles, duplicates, search, pagination, validation |
| `test_tickets.py` | creation, missing equipment, filters, ownership rules, closing rules, dashboard |
| `test_conversations.py` | persistence, privacy between users, conversation memory passed to the LLM |
| `test_agent.py` | tool argument validation, unknown tools, invented equipment, the confirmation rule |
| `test_voice.py` | invalid audio (type, size, fake signature), full pipeline with mocked STT/LLM/TTS, WebSocket auth + events |
| `test_knowledge.py` | guides, search, equipment scoping |

External AI services are never called in tests. `FakeSTT`, `FakeLLM` (scripted replies and tool calls) and
`FakeTTS` are injected through FastAPI dependency overrides.

## CI pipeline

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every push to `main` and on pull requests:

1. **Backend**: Python 3.12 with a PostgreSQL 17 service. Runs `alembic upgrade head`, then `alembic check`
   (fails if models changed without a migration), then pytest against Postgres.
2. **Frontend**: `npm ci`, oxlint, then TypeScript build.
3. **Docker**: builds both images (after 1 and 2 pass), with layer caching.

## Deployment

The Compose file is production-shaped: Postgres with a volume, the API running migrations on start, and nginx serving
the built frontend and proxying `/api` and WebSockets.

**Single VM (any cloud, e.g. a 2 GB droplet):**

```bash
git clone <your-repo> && cd FieldFlow
cp backend/.env.example backend/.env    # strong JWT_SECRET_KEY, GROQ_API_KEY, CORS_ORIGINS=https://your-domain
docker compose up -d --build
```

Put a TLS proxy in front of port 8080 (Caddy: `your-domain { reverse_proxy localhost:8080 }`). Browsers only allow
microphone access on HTTPS or `localhost`. Change the database password in `docker-compose.yml` and stop
publishing ports 5433/8000 publicly.

**Render + Netlify (config files included):** both platforms read their settings from the repository and redeploy on
every push.

1. Backend: Render dashboard > New > Blueprint > pick this repository and set "Blueprint Path" to
   [`backend/render.yaml`](backend/render.yaml). Render creates the API, generates `JWT_SECRET_KEY`, and asks once
   for `GROQ_API_KEY` and `DATABASE_URL` (a free PostgreSQL from [Neon](https://neon.tech) works; use its direct
   connection string).
2. Frontend: Netlify > Add new site > Import an existing project > pick this repository and set "Base directory" to
   `frontend`. The rest comes from [`frontend/netlify.toml`](frontend/netlify.toml).

The Netlify site proxies `/api/*` to `https://fieldflow-api-nbus.onrender.com`. If the Render service gets a different
name, update `VITE_BACKEND_URL` in `frontend/netlify.toml`. The blueprint loads the demo data (`SEED_DEMO`) and uses
browser speech instead of Kokoro, which does not fit in the free plan's memory.

**Other managed platforms (Railway, Fly.io):** deploy `backend/` as a Docker web service with a managed PostgreSQL
(`DATABASE_URL`) and `frontend/` as a static site (`npm run build`, publish `dist/`). Set `VITE_API_URL` to the API's
public URL plus `/api` at build time, and add the frontend origin to `CORS_ORIGINS`. Use `INSTALL_TTS=false` on small
instances; Kokoro needs about 1 GB of RAM.

## Screenshots

| | |
|---|---|
| ![Voice assistant](docs/screenshots/assistant.png) | ![Tickets](docs/screenshots/tickets.png) |
| ![Ticket](docs/screenshots/ticket.png) | ![Equipment](docs/screenshots/equipment.png) |
| ![Knowledge base](docs/screenshots/knowledge.png) | ![Sign in](docs/screenshots/login.png) |

## Roadmap

- Streaming voice: partial transcripts and chunked TTS over the existing WebSocket
- pgvector semantic retrieval behind the `Retriever` interface
- Photo attachments on tickets
- Push notifications for critical tickets

## License

MIT
