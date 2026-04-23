from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.summary import SummaryFormat
from app.schemas.feature_common import SourceReference


class SummaryGenerateRequest(BaseModel):
    document_id: str
    title: str | None = None
    format: SummaryFormat


class SummaryResponse(BaseModel):
    id: str
    document_id: str
    title: str
    format: SummaryFormat
    content: str
    version: int
    created_at: datetime
    sources: list[SourceReference] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class SummaryListResponse(BaseModel):
    summaries: list[SummaryResponse]
