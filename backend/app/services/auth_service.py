
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AuthenticationError, ConflictError
from app.core.security import PasswordHasher, TokenService
from app.db.models import User


class AuthService:
    def __init__(
        self,
        db: AsyncSession,
        hasher: PasswordHasher,
        tokens: TokenService,
    ) -> None:
        self._db = db
        self._hasher = hasher
        self._tokens = tokens

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    async def register(
        self,
        email: str,
        password: str,
    ) -> tuple[User, str]:
        normalized_email = self._normalize_email(email)

        user = User(
            email=normalized_email,
            password_hash=self._hasher.hash(password),
        )

        self._db.add(user)

        try:
            await self._db.commit()
            await self._db.refresh(user)
        except IntegrityError as exc:
            await self._db.rollback()
            raise ConflictError(
                "An account with this email already exists."
            ) from exc

        token = self._tokens.issue(user.id)

        return user, token

    async def authenticate(
        self,
        email: str,
        password: str,
    ) -> tuple[User, str]:
        normalized_email = self._normalize_email(email)

        user = await self._db.scalar(
            select(User).where(User.email == normalized_email)
        )

        # 使用统一错误信息，降低账号枚举风险。
        if user is None or not self._hasher.verify(
            password,
            user.password_hash,
        ):
            raise AuthenticationError(
                "Invalid email or password."
            )

        token = self._tokens.issue(user.id)

        return user, token

    async def get_user(self, token: str) -> User:
        user_id = self._tokens.verify(token)

        if not user_id:
            raise AuthenticationError("Not authenticated.")

        user = await self._db.get(User, user_id)

        if user is None:
            raise AuthenticationError("Not authenticated.")

        return user
