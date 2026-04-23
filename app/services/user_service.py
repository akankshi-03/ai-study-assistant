import structlog
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User

logger = structlog.get_logger(__name__)


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_supabase_user_id(self, supabase_user_id: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.supabase_user_id == supabase_user_id),
        )
        return result.scalar_one_or_none()

    async def create_or_update_from_claims(self, claims: dict) -> User:
        user_metadata = claims.get("user_metadata") or {}

        try:
            user = await self.get_by_supabase_user_id(claims["sub"])

            if user is None:
                user = User(
                    supabase_user_id=claims["sub"],
                    email=claims.get("email"),
                    full_name=user_metadata.get("full_name"),
                    avatar_url=user_metadata.get("avatar_url"),
                    is_active=True,
                )
                self.session.add(user)
            else:
                user.email = claims.get("email", user.email)
                user.full_name = user_metadata.get("full_name", user.full_name)
                user.avatar_url = user_metadata.get("avatar_url", user.avatar_url)

            await self.session.commit()
            await self.session.refresh(user)
            return user
        except SQLAlchemyError as exc:
            await self.session.rollback()
            logger.exception("user.sync_failed", supabase_user_id=claims.get("sub"))
            raise ValueError("Unable to sync authenticated user") from exc
