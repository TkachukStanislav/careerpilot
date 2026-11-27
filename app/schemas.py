from datetime import datetime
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