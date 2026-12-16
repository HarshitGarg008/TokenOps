# TokenOps

### Agentic AI Gateway, Cost Intelligence & Enterprise Knowledge Platform

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![LangGraph](https://img.shields.io/badge/AI-LangGraph-176B58)](https://langchain-ai.github.io/langgraph/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![Redis](https://img.shields.io/badge/Redis-Cache-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![AWS](https://img.shields.io/badge/Deployed%20on-AWS%20EC2-FF9900)](https://aws.amazon.com/ec2/)

**One platform to route, govern, monitor, optimize and evaluate LLM workloads — with enterprise knowledge retrieval and stateful AI agents.**

[Live deployment](https://tokenops-ai.duckdns.org) · [Source code](https://github.com/HarshitGarg008/TokenOps) · [Architecture](#system-architecture) · [Getting started](#getting-started) · [Deployment](#cloud-deployment)

> The HTTPS deployment is hosted on AWS EC2. Demo access may be restricted while public-access safeguards are being validated. Contact the maintainer for access if needed.

## Overview

Organizations adopting multiple LLM providers face fragmented APIs, unpredictable inference costs, duplicated requests, inconsistent security controls and limited visibility into AI quality. TokenOps brings these concerns into a unified, multi-tenant platform rather than requiring each application to implement them independently.

TokenOps combines an LLM gateway, AI FinOps dashboard, enterprise retrieval-augmented generation (RAG), LangGraph-based agent orchestration, guardrails, automated evaluations and distributed observability. It is designed as a modular full-stack system with explicit tenant boundaries, persistent state and measurable execution outcomes.

## Core capabilities

| Capability | Implementation |
|---|---|
| Unified LLM gateway | LiteLLM-backed inference, model aliases, provider abstraction, timeouts and fallback configuration |
| Multi-tenancy | JWT sessions, organization and team membership, RBAC, revocable API keys |
| AI FinOps | Token accounting, model/provider cost breakdowns, latency, usage history and monthly budgets |
| Intelligent routing | Model selection with routing explanations |
| Response caching | Tenant-scoped Redis cache, eligibility checks, TTL and cache-aware cost accounting |
| Rate limiting | Redis-backed API rate limiting |
| Enterprise RAG | Document ingestion, OpenAI embeddings, pgvector, full-text search, hybrid retrieval and citations |
| Agentic AI | Stateful LangGraph supervisor, specialized agents, tools, checkpoints and human approvals |
| AI security | Input/output guardrails, secret detection, prompt-injection patterns and PII redaction |
| AI evaluation | Versioned benchmarks, deterministic metrics, LLM-as-a-judge and persistent evaluation history |
| Observability | Structured logs, OpenTelemetry, Prometheus, Grafana and Jaeger |
| Deployment | Multi-stage Docker builds, Amazon ECR, EC2, Nginx, Caddy and HTTPS |

## System architecture

```mermaid
flowchart TD
    U[Browser / API client] --> C[Caddy HTTPS reverse proxy]
    C --> N[Nginx + React]
    N --> F[FastAPI application]
    F --> A[JWT / RBAC / API keys]
    A --> G[LLM gateway]
    A --> R[Knowledge service]
    A --> S[LangGraph supervisor]
    A --> E[Evaluation runner]
    G --> B[Guardrails / routing / budgets]
    B --> K[(Redis cache and rate limits)]
    B --> L[LiteLLM proxy]
    L --> P[OpenAI / Groq / Google Gemini]
    R --> V[(PostgreSQL + pgvector)]
    R --> O[OpenAI embeddings]
    R --> G
    S --> T[Specialized agents and tool registry]
    T --> R
    T --> G
    T --> V
    S --> V
    E --> G
    E --> R
    E --> S
    E --> V
    G --> V
    F -. optional telemetry .-> M[Prometheus / Grafana / Jaeger]
```

The diagram represents logical components rather than separate independently scaled microservices. The current cloud deployment uses a single EC2 host.

## 1. Unified LLM gateway

- Centralized chat completion interface with provider-independent model aliases.
- API-key authentication and organization/team attribution.
- Request normalization, provider fallback configuration, latency measurement and token accounting.
- Interactive Playground for model selection and generation parameters.
- Intelligent routing, cache-aware execution and usage persistence.

| Alias | Purpose |
|---|---|
| `fast-model` | Low-latency general inference |
| `smart-model` | More demanding reasoning tasks |
| `gemini-model` | Google Gemini inference |

Actual model identifiers and provider credentials are configured in `infrastructure/litellm/config.yaml` and the environment. Aliases intentionally decouple clients from changing provider models.

## 2. Multi-tenancy and access control

- Registration, login, password hashing, JWT authentication and refresh sessions.
- Organization and team management with owner, admin and member roles.
- API key generation and revocation.
- Tenant-scoped analytics, knowledge retrieval, agent threads and evaluation history.
- Protected frontend routes and authenticated API requests.

Tenant isolation is enforced at application boundaries; it is not a claim of independently audited security.

## 3. Cost intelligence and budget management

TokenOps records prompt/completion tokens, model, provider, latency, request status, cache hits and estimated inference cost. Dashboards expose daily usage, model/provider breakdowns, token distribution, latency and paginated usage logs.

Monthly organization budgets support warning thresholds, utilization tracking and pre-request enforcement. Cache hits can remain available without incurring a new inference charge.

**Limitation:** pre-request budget checks are not an atomic reservation system. Concurrent in-flight requests may exceed a configured budget. Provider-side spending limits remain important.

## 4. Redis caching and rate limiting

```mermaid
flowchart TD
    A[Authenticated request] --> B[Guardrails and request policy]
    B --> C{Eligible cache hit?}
    C -- Yes --> D[Validate cached response]
    C -- No --> E[Budget / routing checks]
    E --> F[LiteLLM provider call]
    F --> G[Validate response and cache if eligible]
    D --> H[Record usage and return response]
    G --> H
```

The cache uses tenant-isolated keys and request parameters to avoid cross-organization reuse. Identical eligible requests can avoid a new provider call; changing conversation history or generation settings can change the cache key. Redis also supports API rate limiting. Cache hits are surfaced in usage logs and the Playground.

## 5. Enterprise knowledge and hybrid RAG

```mermaid
flowchart LR
    A[Upload document] --> B[Parse and chunk]
    B --> C[OpenAI embeddings]
    C --> D[(pgvector + metadata)]
    Q[User question] --> E[Query embedding]
    E --> F[Semantic retrieval]
    Q --> G[Full-text retrieval]
    D --> F
    D --> G
    F --> H[Reciprocal Rank Fusion]
    G --> H
    H --> I[Top-K context]
    I --> J[LLM gateway]
    J --> K[Grounded answer + citations]
```

- Document upload, parsing, chunk inspection, embedding and deletion.
- `text-embedding-3-small` with 1536-dimensional vectors in the documented OpenAI configuration.
- PostgreSQL full-text search and semantic similarity search combined with Reciprocal Rank Fusion (RRF).
- Tenant-isolated retrieval, configurable Top-K and bounded context construction.
- Source citations, retrieval/generation metrics and cost attribution.
- Knowledge Base and Knowledge Assistant interfaces with persistent model and Top-K preferences.

## 6. Stateful multi-agent orchestration

TokenOps uses LangGraph `StateGraph` to coordinate specialized agents through shared execution state and conditional routing. The supervisor selects relevant agents rather than invoking every agent for every request.

```mermaid
flowchart TD
    A[User objective] --> B[Initialize state]
    B --> S[Supervisor]
    S --> C[Cost agent]
    S --> D[Budget agent]
    S --> E[Routing agent]
    S --> F[Anomaly agent]
    S --> G[RAG agent]
    S --> H[Optimization agent]
    S --> I[General agent]
    C & D & E & F & G & H & I --> T[Tool execution / shared state]
    T --> J{Approval required?}
    J -- Yes --> K[Pause and persist checkpoint]
    K --> L[Human approval / rejection]
    L --> S
    J -- No --> S
    S --> M[Response synthesis]
    M --> N[Final answer and execution metrics]
```

| Agent | Responsibility |
|---|---|
| Cost | Analyze inference spend and token usage |
| Budget | Inspect budget utilization and remaining allocation |
| Routing | Analyze model selection and routing |
| Anomaly | Identify unusual usage patterns |
| RAG | Retrieve organization knowledge and citations |
| Optimization | Recommend efficiency and cost improvements |
| General | Handle general platform objectives |

The tool registry includes `health_check`, `estimate_token_cost`, `get_usage_summary`, `get_cost_by_model`, `get_cost_by_provider`, `get_daily_usage`, `get_latency`, `get_token_distribution`, `get_budget_status` and `query_knowledge`.

Reliability features include PostgreSQL-backed checkpoints, persistent conversation threads, bounded history, structured output validation, deterministic fallback routing, execution limits, tool timeouts/retries, advisory locks, idempotency, approval fingerprints and human-in-the-loop resumption. The frontend exposes execution timelines, tool results, token/cost metrics and approval controls, with SSE and polling fallback.

## 7. Guardrails and AI security

The centralized guardrail engine provides pattern-based prompt-injection and jailbreak detection, system-prompt extraction checks, input length validation, Unicode normalization, credential/API key/JWT/private-key detection, email PII redaction and input/output validation, including cached responses. It integrates with gateway, RAG and agent workflows.

These controls are defense-in-depth measures, not a guarantee against all adversarial inputs or information leakage.

## 8. Evaluation framework

| Evaluation area | Representative metrics |
|---|---|
| LLM | Exact match, correctness, relevance |
| RAG | Retrieval recall, citation validity, source recall, faithfulness |
| Agents | Routing precision/recall/F1, tool recall, task completion, unnecessary execution |
| Guardrails | Detection accuracy, false positives, PII redaction |
| Performance | Latency, tokens, estimated cost and cache hits |

The framework includes versioned benchmark datasets, deterministic metrics, structured LLM judge responses, pass/fail/error classification, persisted runs, tenant-scoped history and an evaluation dashboard. LLM judge scores are estimates, not definitive ground truth.

## 9. Observability

- Structured JSON logs with request and trace correlation.
- OpenTelemetry instrumentation for FastAPI, HTTPX, SQLAlchemy and Redis.
- Prometheus metrics, Grafana dashboards and Jaeger distributed traces.
- Visibility into latency, errors, gateway requests and AI workflow execution.

The observability stack is implemented for local/full-stack deployments but temporarily disabled on the resource-constrained EC2 instance.

## Technology stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy Async, Alembic, HTTPX, Uvicorn |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Axios, React Router, Lucide, Sonner |
| AI | LiteLLM, LangChain, LangGraph, OpenAI, Groq, Google Gemini |
| Data | PostgreSQL 16, pgvector, Redis, full-text search |
| Observability | OpenTelemetry, Prometheus, Grafana, Jaeger |
| Testing | Pytest, pytest-asyncio, Vitest, React Testing Library, MSW |
| Tooling | uv, Ruff, Oxlint, Git, Docker Compose |
| Cloud | AWS EC2, ECR, IAM, Nginx, Caddy, DuckDNS |

## Repository structure

Selected paths (not an exhaustive directory listing):

```text
TokenOps/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── rag/
│   │   ├── guardrails/
│   │   ├── evaluations/
│   │   ├── observability/
│   │   └── main.py
│   ├── alembic/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── infrastructure/
│   ├── litellm/
│   ├── nginx/
│   └── prometheus/
├── .github/workflows/
├── .env.production.example
├── alembic.ini
├── docker-compose.yml
├── docker-compose.prod.yml
├── pyproject.toml
└── uv.lock
```

## Getting started

### Prerequisites

- Git, Docker Engine/Desktop and Docker Compose v2 or later.
- Python 3.12 and `uv` for backend development.
- Node.js 22 and npm for frontend development.
- Provider API credentials for the models and embedding service you intend to use.
- Sufficient RAM for the selected services; the complete observability stack requires additional headroom.

### Clone the repository

```bash
git clone https://github.com/HarshitGarg008/TokenOps.git
cd TokenOps
```

### Run the production-style core stack locally

```bash
cp .env.production.example .env.production
chmod 600 .env.production
```

Edit `.env.production` using the example and application settings as the source of truth. Configure database credentials, JWT signing secrets, the LiteLLM master key, provider credentials and application URLs. Use strong unique secrets; the backend and LiteLLM must agree on the proxy master key. Docker service URLs must use Compose hostnames rather than localhost.

Set the local image references in the environment file if necessary:

```dotenv
BACKEND_IMAGE=tokenops-backend:local
FRONTEND_IMAGE=tokenops-frontend:local
```

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml config --quiet
docker compose --env-file .env.production -f docker-compose.prod.yml build backend frontend
docker compose --env-file .env.production -f docker-compose.prod.yml up -d frontend
docker compose --env-file .env.production -f docker-compose.prod.yml ps -a
```

The frontend dependency chain starts PostgreSQL, Redis, LiteLLM, the migration service and FastAPI. Allow time for Python imports and health checks. The migration service is expected to exit successfully with code `0`.

Open <http://localhost:8080>. To run the full observability stack, configure its credentials and endpoints, enable observability in the backend, then start the `prometheus`, `grafana` and `jaeger` services.

### Development workflow

Configure the development `.env` according to the repository settings, then start the required infrastructure and run the backend and frontend separately:

```bash
uv sync --locked
docker compose up -d postgres redis
uv run --env-file .env alembic upgrade head
PYTHONPATH=backend uv run --env-file .env uvicorn app.main:app --reload --port 8000
```

Start the LiteLLM proxy using the configured development environment and `infrastructure/litellm/config.yaml` (in a separate terminal):

```bash
uv run --env-file .env litellm --config infrastructure/litellm/config.yaml --host 127.0.0.1 --port 4000
```

Frontend, in another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Development frontend: <http://localhost:5173>. FastAPI Swagger UI: <http://localhost:8000/docs> when enabled. The development commands assume the environment URLs match the chosen local service ports; inspect `docker-compose.yml` and application settings if your configuration differs.

## Testing and quality checks

From the repository root, with test dependencies and any required test infrastructure configured:

```bash
uv run pytest
uv run ruff check .
cd frontend
npm ci
npx vitest run
npx oxlint
npm run build
```

Coverage includes gateway behavior, authentication and tenant isolation, caching, retrieval, agent orchestration, guardrails, evaluations and frontend components. Live provider tests require valid credentials and may incur charges. Use a dedicated test database; never point destructive tests at production.

## Cloud deployment

The current deployment runs in AWS Sydney (`ap-southeast-2`) on an x86-64 EC2 instance. Backend and frontend images are built for `linux/amd64`, tagged by Git commit and published to private Amazon ECR repositories. EC2 authenticates to ECR using an IAM instance role rather than permanent AWS access keys on the server.

```mermaid
flowchart LR
    U[Internet] --> D[DuckDNS]
    D --> C[Caddy HTTPS on EC2]
    C --> N[Nginx localhost:8080]
    N --> F[FastAPI]
    F --> L[LiteLLM]
    F --> R[(Redis)]
    F --> P[(PostgreSQL + pgvector)]
    E[Amazon ECR] --> F
    E --> N
```

The production Compose stack includes `postgres`, `redis`, `migrate`, `litellm`, `backend` and `frontend`. PostgreSQL uses a persistent Docker volume. Caddy terminates TLS and forwards traffic to the loopback-bound frontend; internal service ports are not intended for public exposure.

The current host has approximately 2 GiB physical RAM and 4 GiB swap. Core services have passed startup health checks; this is a single-host demonstration deployment, not a high-availability or load-certified production cluster.

### Operational checks

```bash
cd /opt/tokenops
alias dc='docker compose -p tokenops-production --env-file .env.production -f docker-compose.prod.yml'
dc ps -a
dc logs --tail=100 backend
docker stats --no-stream
free -h
curl -I http://127.0.0.1:8080
```

Do not commit environment files, SSH keys, provider keys or DuckDNS tokens. Restrict SSH to trusted IPs and retain restricted HTTPS access until registration and spending safeguards are validated. Do not use domain-wide HTTP Basic Authentication alongside the application's Bearer-token authentication, as both use the Authorization header.

## Deployment status and roadmap

| Milestone | Status |
|---|---|
| Gateway, tenancy, analytics, budgets and caching | Implemented |
| Enterprise RAG and multi-agent orchestration | Implemented |
| Guardrails and evaluation framework | Implemented |
| Observability stack | Implemented; deferred on current EC2 host |
| Production Docker images and ECR | Deployed |
| EC2 core services and migrations | Deployed |
| DuckDNS and Caddy HTTPS | Configured |
| Automated GitHub Actions deployment with AWS OIDC/SSM | Planned / pending verification |
| Automated S3 backups and restore drills | Planned |
| Automatic DNS updates and centralized secrets | Planned |
| Public registration controls and global spending safeguards | Pending validation |
| Load testing, concurrency tuning and high availability | Planned |

## Engineering trade-offs

TokenOps prioritizes a modular application architecture and reproducible deployment over premature service decomposition. Redis reduces repeated inference work; PostgreSQL provides durable relational state, vector search and agent checkpoints; LiteLLM isolates provider-specific details; LangGraph enables conditional and resumable workflows. The single EC2 instance is intentionally economical, but creates a single point of failure. Scaling, recovery testing, provider quota controls and security review are required before unrestricted production use.

## Author

**Harshit Garg** — [GitHub](https://github.com/HarshitGarg008)

TokenOps is a portfolio engineering project exploring AI infrastructure, backend engineering, distributed systems, AI FinOps and reliable agentic workflows.

## Acknowledgments

Built with the open-source ecosystems of FastAPI, React, LiteLLM, LangChain, LangGraph, PostgreSQL, pgvector, Redis, OpenTelemetry, Prometheus, Grafana, Jaeger, Docker and Caddy.
