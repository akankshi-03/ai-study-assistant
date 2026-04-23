from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.summary import SummaryFormat
from app.models.summary import Summary


class SummaryService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_summary(
        self,
        *,
        user_id: str,
        document_id: str,
        title: str,
        format_value: SummaryFormat,
        content: str,
        metadata_json: dict,
    ) -> Summary:
        summary = Summary(
            user_id=user_id,
            document_id=document_id,
            title=title,
            format=format_value,
            content=content,
            version=1,
            metadata_json=metadata_json,
        )
        self.session.add(summary)
        await self.session.commit()
        await self.session.refresh(summary)
        return summary

    async def list_summaries_for_user(
        self,
        *,
        user_id: str,
        document_id: str | None = None,
    ) -> list[Summary]:
        statement = select(Summary).where(Summary.user_id == user_id).order_by(Summary.created_at.desc())
        if document_id is not None:
            statement = statement.where(Summary.document_id == document_id)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_summary_for_user(self, *, summary_id: str, user_id: str) -> Summary | None:
        result = await self.session.execute(
            select(Summary).where(
                Summary.id == summary_id,
                Summary.user_id == user_id,
            ),
        )
        return result.scalar_one_or_none()
