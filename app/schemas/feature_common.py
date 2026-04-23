from pydantic import BaseModel


class SourceReference(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    page_number: int | None
    chunk_index: int
    similarity_score: float | None = None
    content: str
