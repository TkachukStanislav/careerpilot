# CareerPilot

A backend service that helps with job hunting: it searches vacancies by meaning, scores how well a CV matches them, drafts cover letters and answers questions about your documents with citations.

Python, FastAPI, Postgres + pgvector, Redis, Docker, Gemini API, AWS.

## Features

- **Semantic vacancy search** with a self-hosted embedding model.
- **Vacancy analysis and CV matching** with structured (typed) model output.
- **RAG over your documents** (text or PDF) with hybrid search (vector + full-text): answers cite the source chunks, and say so when the documents do not contain the answer.
- **Agent with tools** (up to 5 steps), also built with **LangGraph** (`POST /agent/graph`) and tested with a mocked model, and an **MCP server** that exposes vacancy search to MCP clients.
- **Cover letter drafts** that a human approves or rejects. Nothing is sent automatically.
- **Cost and abuse control:** usage log, $1 daily budget and a rate limit on `/ask`, answer cache.
- **Reliability:** retries, fallback model, the API keeps working if Redis is down.

## Architecture

```text
Client --HTTPS--> Caddy --> FastAPI --> Postgres + pgvector
                               |------> Redis (cache, rate limit, chat history)
                               |------> Text Embeddings Inference
                               |------> Gemini API
```

The design decisions and trade-offs are in [docs/design.md](docs/design.md).

## Run locally

You need Docker and a Gemini API key.

```bash
cp .env.example .env              # then set GEMINI_API_KEY
docker compose up -d --build
docker compose run --rm api alembic upgrade head
curl http://localhost:8000/health
```

The interactive API docs are at `http://localhost:8000/docs`.

```bash
curl -X POST http://localhost:8000/documents \
  -H "Content-Type: application/json" \
  -d '{"title":"Test CV","text":"John built REST APIs with FastAPI and PostgreSQL."}'

curl -X POST "http://localhost:8000/ask?question=Which%20databases%20does%20John%20know%3F"
```

Use made-up data only if you are on the free Gemini tier.

## Main endpoints

| Endpoint | What it does |
|---|---|
| `POST /vacancies`, `GET /vacancies/search` | store and search vacancies |
| `POST /vacancies/{id}/analyze`, `/match`, `/letter` | analyze, score a CV, draft a letter |
| `POST /drafts/{id}/approve`, `/reject` | human decision on a draft |
| `POST /documents`, `/documents/pdf` | add documents |
| `POST /ask` | answer with citations |
| `POST /agent/run` | agent with tools |
| `GET /usage`, `/usage/by-endpoint` | token and cost statistics |

## Tests and evals

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
python -m evals.run            # vacancy analysis, pass threshold 80%
python -m evals.run_attacks    # prompt injection attacks
```

Unit tests run in GitHub Actions on every push. The evals call the real model, so they are started manually.

## Deployment

Deployed and tested on a single AWS EC2 instance with `docker-compose.prod.yaml`: Caddy terminates HTTPS and exposes only `/health` and `/ask`, the database, Redis and the embedding service are not published, secrets live in `.env` on the server. Step by step: [docs/deploy-aws.md](docs/deploy-aws.md).

There is no permanent demo link: the server is stopped when not in use to save cost.

## Limitations

- No user accounts or authentication (single-user project).
- Prompt injection defence covers vacancy analysis and CV matching, not every endpoint.
- No database backups, monitoring or alerting.
- Small eval sets.
