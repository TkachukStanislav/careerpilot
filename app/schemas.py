from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class VacancyCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200, examples=["Python AI Engineer"])
    company: str = Field(..., min_length=1, max_length=200, examples=["TechCorp"])
    description: str = Field(..., min_length=10, examples=["Looking for a Python developer experienced with FastAPI, PostgreSQL, and RAG pipelines."])


class VacancyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: str
    description: str
    created_at: datetime


class VacancyAnalysis(BaseModel):
    skills: list[str] = Field(description="Технічні навички, яких вимагає вакансія")
    level: Literal["junior", "middle", "senior", "unknown"] = Field(description="Рівень кандидата, якщо його не дано то unknown")
    salary: str | None = Field(description="Зарплата, якщо вказана, інакше null")
    summary: str = Field(description="Суть вакансії в одному-двох реченнях")
class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100, description="Наскільки резюме відповідає вакансії, від 0 до 100")
    matched: list[str] = Field(description="Вимоги вакансії, які є в резюме")
    missing: list[str] = Field(description="Вимоги вакансії, яких у резюме нема")
    advice: str = Field(description="Одна порада кандидату")
class MatchRequest(BaseModel):
    resume: str = Field(..., min_length=20, examples=["Python developer, 1 рік досвіду: FastAPI, PostgreSQL, Git."])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, examples=["Мене звати Стас"])



class DocumentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, examples=["Вигадане резюме"])
    text: str = Field(..., min_length=20)


class JudgeVerdict(BaseModel):
    supported: bool = Field(description="true, якщо кожне твердження відповіді підтверджене фрагментами")
    reason: str = Field(description="Одне речення: чому так")