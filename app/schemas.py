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
    level: Literal["junior", "middle", "senior", "unknown"] = Field(description="Рівень кандидата")
    salary: str | None = Field(description="Зарплата, якщо вказана, інакше null")
    summary: str = Field(description="Суть вакансії в одному-двох реченнях")