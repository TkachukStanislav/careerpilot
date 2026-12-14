# CareerPilot: design document

## 1. Problem and requirements

### Problem
Job hunting is slow: reading vacancies, comparing them with your CV and writing a cover letter takes a lot of time.

### User
A junior or middle developer looking for a job. Currently a single user.

### Main features
1. Store vacancies and search them by meaning.
2. Analyze a vacancy and score how well a CV matches it.
3. Draft a cover letter; a human approves or rejects it.
4. Answer questions about uploaded documents with citations.

### Non-functional requirements
- Latency: `/ask` answers within 10 seconds (measured once: about 4.7 s).
- Cost: model spend is capped at $1 per day.
- Abuse protection: 10 requests per minute per IP.
- Reliability: the API works without Redis; model server errors are retried, then a fallback model is used.
- Security: secrets are not in git; only `/health` and `/ask` are public.
- Privacy: no real CVs are sent to the free model tier.

Most important: cost and abuse protection. Every model call costs money, so an unprotected public endpoint could burn the whole budget.

### Out of scope
User accounts, multiple users, automatic job applications.

## 2. Architecture

```text
Internet --HTTPS--> Caddy --> API (FastAPI) --> Postgres + pgvector (data, vector search)
                                  |---------> Redis (cache, rate limit counter)
                                  |---------> TEI (text embeddings)
                                  |---------> Gemini API (answers)
```

All services except the Gemini API run on one EC2 instance with Docker Compose.

### Request path of `/ask`
The order goes from cheap checks to expensive ones.

1. Caddy terminates HTTPS and lets only `/health` and `/ask` through.
2. Rate limit in Redis: more than 10 requests per minute from one IP gives 429.
3. Cache lookup in Redis: a stored answer is returned immediately.
4. Daily budget check in Postgres: if it is spent, 503.
5. TEI turns the question into a vector.
6. Postgres finds chunks by meaning and by words, and the two lists are merged.
7. Gemini answers using only those chunks.
8. The answer with citations is returned and cached for 24 hours.

The budget check comes after the cache because a cached answer costs nothing.

## 3. Data and RAG

### Ingestion (once per document)
Text is split into chunks of 300 characters with a 40 character overlap. TEI turns each chunk into a vector, and the vector is stored in Postgres (pgvector).

### Question answering
Hybrid search: vector search (cosine distance) and Postgres full-text search each return 10 candidates, and reciprocal rank fusion picks the best 3. Gemini answers using only those chunks and cites them as `[1]`, `[2]`.

On a small hand-made set of 12 questions, vector search alone put the right chunk in the top 3 for 11, keyword search for 8, hybrid for 12. A cross-encoder reranker was tried and did worse (10 of 12), so it is not used. Known limitation: the full-text search has no index yet.

### Decisions
- Chunks instead of whole documents: the model gets only what it needs, which is cheaper and more precise.
- Overlap: a sentence on a chunk border is not lost.
- pgvector: vectors live next to the data, so no separate vector database is needed.
- Citations: the user can check where the answer comes from.

### When the answer is not in the documents
The system prompt tells the model to say that the documents do not contain it and not to use outside knowledge.

Known limitation: there is no similarity threshold, so an unrelated question still retrieves 3 chunks and costs a model call. A distance threshold could answer "not found" without calling the model.

## 4. Reliability, security and cost

### Failure handling
| What goes wrong | Behaviour |
|---|---|
| Model returns 5xx | retries, then a fallback model, then 503 |
| Redis is down | `/ask` still works, without cache and rate limit; `/chat` fails because its history lives in Redis |
| Database is down | only cached answers still work; `/health` returns 503 |
| Too many requests | more than 10 per minute per IP gives 429 |
| Spend grows | daily budget of $1, then 503 (cached answers still work) |
| Repeated questions | cached for 24 hours, no model call |

### Security
- In vacancy analysis and CV matching, untrusted text is wrapped in tags and treated as data; attack evals check this. The cover letter and `/ask` do not do this yet.
- Secrets live in `.env`, outside git and outside the Docker image.
- Only `/health` and `/ask` are public; the database, Redis and TEI are reachable only inside the Docker network.
- SSH is allowed only from the owner's IP.

### Known weaknesses
- `/ask` has no authentication.
- Prompt injection defence does not cover every endpoint.
- No database backups.
- One machine is a single point of failure.

## 5. Trade-offs and scaling

### Trade-offs
| Choice | Gained | Paid |
|---|---|---|
| pgvector instead of a separate vector database | one service, simple | slower with millions of vectors |
| One EC2 instance | cheap | single point of failure |
| Self-hosted TEI | no per-call embedding cost, text is not sent out for embedding | about 1.8 GB of memory |
| Redis is optional | the API survives a Redis outage | no rate limit while it is down |

Retrieved chunks are still sent to Gemini to write the answer.

### At 100 times more users
1. The model breaks first: rate limit (15 requests per minute on the free tier) and the $1 daily budget.
2. Then the single machine: embeddings load the CPU.

Plan: paid model tier, a request queue and more caching; several API instances behind a load balancer with a managed database (RDS); a vector index when the number of chunks grows. Multiple users also need authentication (for example JWT) and filtering every query by user id.

## 6. Quality

| Check | What it catches | Last result |
|---|---|---|
| pytest (20 tests), runs in CI on every push | broken code | all passed |
| Vacancy eval | wrong vacancy analysis | 9 of 9 |
| RAG eval | wrong retrieval or answer | 4 of 4 |
| Attack eval | successful prompt injection | 7 of 7 blocked |
| LLM-as-judge | answers not supported by the sources | used in evals |
| Langfuse tracing | what happened inside one `/ask` request | used locally |

Tests check the code, where the result is always the same. Evals check the model, where answers vary, so they use a pass threshold (80% for the vacancy eval).

Limitations: the eval sets are small, the attack eval is not in CI, and there is no monitoring or alerting on the server.
