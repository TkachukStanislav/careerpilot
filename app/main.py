from fastapi import FastAPI, HTTPException, Query, Response, status, UploadFile, Request
from pypdf import PdfReader
from sqlalchemy import func, select, text
from fastapi.responses import StreamingResponse
from fastapi.responses import JSONResponse
from google.genai import errors


from langfuse import observe
from app.citations import cited_numbers
from app.db import SessionLocal
from app.embeddings import embed
from app.models import UsageLog, Vacancy, Draft, Chunk, Document
from app.schemas import VacancyCreate, VacancyResponse, VacancyAnalysis, MatchRequest, MatchResult, ChatRequest, DocumentCreate
from app.search import search_vacancies, search_chunks, search_chunks_hybrid
from app.agent_graph import run_graph_agent
from app.llm import generate_text, analyze_vacancy, compare_resume, stream_text, chat_reply, ask_with_tools, answer_with_tools, run_agent, draft_letter, answer_from_context, read_image
from app.cache import redis_client, ask_cache_key, hit_limit, cache_get, cache_set    
from app.chunking import split_text
from app.budget import spent_today
from app.config import settings
import app.tracing  # noqa: F401
import re
import json

app = FastAPI(title="CareerPilot")
@app.exception_handler(errors.ServerError)
async def gemini_unavailable(request, exc):
    return JSONResponse(
        status_code=503,
        content={"detail": "Сервіс моделі тимчасово недоступний, спробуйте пізніше"},
    )
async def check_redis() -> bool:
    try:
        await redis_client.ping()
        return True
    except Exception:
        return False

async def check_db() -> bool:
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

@app.get("/health")
async def health(response: Response):
    db_ok = await check_db()
    redis_ok = await check_redis()
    if not db_ok:
        response.status_code = 503
    return {
        "db": "ok" if db_ok else "error",
        "redis": "ok" if redis_ok else "error",
    }


@app.post("/vacancies", response_model=VacancyResponse, status_code=status.HTTP_201_CREATED)
async def create_vacancy(payload: VacancyCreate):
    text_to_embed = f"{payload.title}\n{payload.company}\n{payload.description}"
    vector = await embed(text_to_embed)

    vacancy = Vacancy(
        title=payload.title,
        company=payload.company,
        description=payload.description,
        embedding=vector,
    )

    async with SessionLocal() as session:
        session.add(vacancy)
        await session.commit()
        await session.refresh(vacancy)
        return vacancy


@app.get("/vacancies/search", response_model=list[VacancyResponse])
async def semantic_search(
    q: str = Query(..., min_length=2, description="Пошуковий запит за змістом"),
    limit: int = Query(3, ge=1, le=20),
):
    return await search_vacancies(query=q, limit=limit)


@app.get("/vacancies/{vacancy_id}", response_model=VacancyResponse)
async def get_vacancy(vacancy_id: int):
    async with SessionLocal() as session:
        result = await session.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
        vacancy = result.scalar_one_or_none()
        if not vacancy:
            raise HTTPException(status_code=404, detail="Vacancy not found")
        return vacancy
@app.post("/llm/test")
async def test_llm(prompt: str = Query("Привіт! Підтверди, що ти працюєш.")):
    reply = await generate_text(prompt=prompt, endpoint="/llm/test")
    return {"reply": reply}


@app.get("/usage")
async def get_usage_stats():
    async with SessionLocal() as session:
        result = await session.execute(
            select(
                func.count(UsageLog.id).label("total_requests"),
                func.coalesce(func.sum(UsageLog.input_tokens), 0).label("total_input_tokens"),
                func.coalesce(func.sum(UsageLog.output_tokens), 0).label("total_output_tokens"),
                func.coalesce(func.sum(UsageLog.cost_usd), 0.0).label("total_cost_usd"),
            )
        )
        row = result.one()
        return {
            "total_requests": row.total_requests,
            "total_input_tokens": row.total_input_tokens,
            "total_output_tokens": row.total_output_tokens,
            "total_cost_usd": round(row.total_cost_usd, 6),
        }
@app.post("/vacancies/{vacancy_id}/analyze", response_model=VacancyAnalysis)
async def analyze_saved_vacancy(vacancy_id: int):
    vacancy = await get_vacancy(vacancy_id)
    text = f"{vacancy.title}\n{vacancy.company}\n{vacancy.description}"
    return await analyze_vacancy(text)
@app.post("/vacancies/{vacancy_id}/match", response_model=MatchResult)
async def match_saved_vacancy(vacancy_id: int, payload: MatchRequest):
    vacancy = await get_vacancy(vacancy_id)
    vacancy_text = f"{vacancy.title}\n{vacancy.company}\n{vacancy.description}"
    return await compare_resume(vacancy_text, payload.resume)

@app.post("/llm/stream")
async def stream_llm(prompt: str = Query("Дай 10 порад, як підготуватися до співбесіди")):
    return StreamingResponse(stream_text(prompt), media_type="text/plain; charset=utf-8")



@app.post("/chat/{chat_id}")
async def chat_endpoint(chat_id: str, payload: ChatRequest):
    reply = await chat_reply(chat_id, payload.message)
    return {"reply": reply}

@app.get("/usage/by-endpoint")
async def get_usage_by_endpoint():
    async with SessionLocal() as session:
        result = await session.execute(
            select(
                UsageLog.endpoint,
                func.count(UsageLog.id).label("requests"),
                func.sum(UsageLog.cost_usd).label("cost_usd"),
            )
            .group_by(UsageLog.endpoint)
            .order_by(func.sum(UsageLog.cost_usd).desc())
        )

        rows = []
        for row in result:
            rows.append(
                {
                    "endpoint": row.endpoint,
                    "requests": row.requests,
                    "cost_usd": round(row.cost_usd, 6),
                }
            )
        return rows



@app.post("/agent/step")
async def agent_step(question: str = Query("Знайди вакансії для Python бекенда")):
    return await ask_with_tools(question)

@app.post("/agent/answer")
async def agent_answer(question: str = Query("Знайди вакансії для Python бекенда")):
    return {"answer": await answer_with_tools(question)}



@app.post("/agent/run")
async def agent_run(question: str = Query("Знайди вакансії для Python бекенда, відкрий найцікавішу і скажи, що в ній вимагають")):
    return {"answer": await run_agent(question)}


@app.post("/agent/graph")
async def agent_graph_run(question: str = Query(..., min_length=3)):
    return {"answer": await run_graph_agent(question)}



@app.post("/vacancies/{vacancy_id}/letter")
async def letter_for_vacancy(vacancy_id: int, payload: MatchRequest):
    vacancy = await get_vacancy(vacancy_id)
    vacancy_text = f"{vacancy.title}\n{vacancy.company}\n{vacancy.description}"
    letter_text = await draft_letter(vacancy_text, payload.resume)

    draft = Draft(vacancy_id=vacancy_id, text=letter_text)
    async with SessionLocal() as session:
        session.add(draft)
        await session.commit()
        await session.refresh(draft)
    return {"draft_id": draft.id, "status": draft.status, "text": draft.text}



async def set_draft_status(draft_id: int, new_status: str) -> dict:
    async with SessionLocal() as session:
        draft = await session.get(Draft, draft_id)
        if draft is None:
            raise HTTPException(status_code=404, detail="Draft not found")
        if draft.status != "pending":
            raise HTTPException(status_code=409, detail=f"Draft already {draft.status}")
        draft.status = new_status
        await session.commit()
        return {"draft_id": draft.id, "status": draft.status}



@app.post("/drafts/{draft_id}/approve")
async def approve_draft(draft_id: int):
    return await set_draft_status(draft_id, "approved")


@app.post("/drafts/{draft_id}/reject")
async def reject_draft(draft_id: int):
    return await set_draft_status(draft_id, "rejected")


async def save_document(title: str, text: str) -> dict:
    pieces = split_text(text)

    async with SessionLocal() as session:
        document = Document(title=title)
        session.add(document)
        await session.flush()
        for number, piece in enumerate(pieces):
            vector = await embed(piece)
            session.add(Chunk(document_id=document.id, position=number, text=piece, embedding=vector))
        await session.commit()
        return {"document_id": document.id, "chunks": len(pieces)}

        

@app.post("/documents", status_code=status.HTTP_201_CREATED)
async def create_document(payload: DocumentCreate):
    return await save_document(payload.title, payload.text)



@app.get("/search/chunks")
async def chunk_search(q: str = Query(..., min_length=2), limit: int = Query(3, ge=1, le=10)):
    rows = await search_chunks(q, limit)
    return [
        {"document_id": c.document_id, "position": c.position, "distance": round(d, 3), "text": c.text}
        for c, d in rows
    ]




@app.post("/ask")
@observe()
async def ask_documents(request: Request, question: str = Query(..., min_length=3), document_id: int | None = None):
    client_id = request.client.host
    if await hit_limit(client_id):
        raise HTTPException(status_code=429, detail="Too many requests")
    key = ask_cache_key(question, document_id)
    cached = await cache_get(key)
    if cached:
        return json.loads(cached)
    if await spent_today() >= settings.daily_budget_usd:
        raise HTTPException(status_code=503, detail="Daily budget exceeded")
    rows = await search_chunks_hybrid(question, limit=3, document_id=document_id)
    fragments = [chunk.text for chunk, distance in rows]
    answer = await answer_from_context(question, fragments)
    cited = cited_numbers(answer)
    sources = [
        {"number": number, "document_id": chunk.document_id, "position": chunk.position, "text": chunk.text}
        for number, (chunk, distance) in enumerate(rows, start=1)
        if number in cited
    ]
    result = {"answer": answer, "sources": sources}
    await cache_set(key, json.dumps(result), 86400)
    return result



@app.post("/documents/pdf", status_code=status.HTTP_201_CREATED)
async def upload_pdf(file: UploadFile):
    reader = PdfReader(file.file)
    pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    if not pdf_text.strip():
        raise HTTPException(status_code=400, detail="У PDF немає тексту")
    return await save_document(file.filename, pdf_text)

@app.post("/vacancies/screenshot")
async def vacancy_from_screenshot(file: UploadFile):
    if file.content_type not in ("image/png", "image/jpeg"):
        raise HTTPException(status_code=400, detail="Потрібна картинка PNG або JPEG")
    data = await file.read()
    return {"text": await read_image(data, file.content_type)}
