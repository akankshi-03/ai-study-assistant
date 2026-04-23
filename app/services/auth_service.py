from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt
import requests

from app.core.config import get_settings
from app.models.user import User
from app.services.user_service import UserService


class SupabaseAuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()
        self.user_service = UserService(session=session)

    async def authenticate_access_token(self, token: str) -> User:
        claims = self._decode_access_token(token)
        return await self.user_service.create_or_update_from_claims(claims)

    def _decode_access_token(self, token: str) -> dict:
        try:
            # 1. Fetch Supabase JWKS (public keys)
            jwks_url = f"{self.settings.supabase_url}/auth/v1/.well-known/jwks.json"
            jwks = requests.get(jwks_url, timeout=10).json()

            # 2. Read token header (to get kid)
            unverified_header = jwt.get_unverified_header(token)

            if "kid" not in unverified_header:
                raise ValueError("Invalid token header: missing kid")

            # 3. Match correct key from JWKS
            key = None
            for k in jwks.get("keys", []):
                if k.get("kid") == unverified_header["kid"]:
                    key = k
                    break

            if key is None:
                raise ValueError("Matching JWKS key not found")

            # 4. Decode token using ES256 public key
            claims = jwt.decode(
                token,
                key,
                algorithms=["ES256"],
                audience=self.settings.supabase_jwt_audience,
                issuer=self.settings.supabase_issuer,
            )

            # 5. Validate required fields
            if "sub" not in claims:
                raise ValueError("Token subject is missing")

            return claims

        except Exception as exc:
            raise ValueError("Invalid or expired access token") from exc