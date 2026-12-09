from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OpportunityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    client: str | None = Field(default=None, max_length=200)


class OpportunityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    client: str | None
    created_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    opportunity_id: int
    filename: str
    size_bytes: int
    page_count: int
    created_at: datetime


class DocumentDetail(DocumentOut):
    text: str
