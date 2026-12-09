
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.models import ChatSession, Message


class SessionService:
    """会话和消息管理，所有用户级查询都进行归属校验。"""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(
        self,
        user_id: str,
        connection_id: str | None = None,
    ) -> ChatSession:
        session = ChatSession(
            user_id=user_id,
            connection_id=connection_id,
        )
        self._db.add(session)
        await self._db.commit()
        await self._db.refresh(session)
        return session

    async def list_all(self, user_id: str) -> list[ChatSession]:
        result = await self._db.scalars(
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(ChatSession.created_at.desc())
        )
        return list(result)

    async def get_owned(
        self,
        user_id: str,
        session_id: str,
    ) -> ChatSession:
        result = await self._db.scalar(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user_id,
            )
        )

        if result is None:
            raise NotFoundError("Chat session not found.")

        return result

    async def get_owned_message(
        self,
        user_id: str,
        session_id: str,
        message_id: str,
    ) -> tuple[ChatSession, Message]:
        session = await self.get_owned(user_id, session_id)

        message = await self._db.scalar(
            select(Message).where(
                Message.id == message_id,
                Message.session_id == session.id,
            )
        )

        if message is None:
            raise NotFoundError("Message not found.")

        return session, message

    async def messages(
        self,
        session_id: str,
        limit: int | None = None,
    ) -> list[Message]:
        query = select(Message).where(
            Message.session_id == session_id
        )

        if limit is not None:
            if limit <= 0:
                raise ValueError("limit must be greater than zero")

            result = await self._db.scalars(
                query.order_by(Message.seq.desc()).limit(limit)
            )
            return list(reversed(list(result)))

        result = await self._db.scalars(
            query.order_by(Message.seq)
        )
        return list(result)

    async def delete(
        self,
        user_id: str,
        session_id: str,
    ) -> None:
        session = await self.get_owned(user_id, session_id)

        await self._db.execute(
            delete(Message).where(
                Message.session_id == session.id
            )
        )

        await self._db.delete(session)
        await self._db.commit()

    async def rename(
        self,
        session: ChatSession,
        title: str,
    ) -> None:
        session.title = title
        await self._db.commit()

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        **extra,
    ) -> Message:
        next_seq = await self._db.scalar(
            select(
                func.coalesce(func.max(Message.seq), 0) + 1
            ).where(
                Message.session_id == session_id
            )
        )

        message = Message(
            session_id=session_id,
            seq=next_seq,
            role=role,
            content=content,
            **extra,
        )

        self._db.add(message)
        await self._db.commit()
        await self._db.refresh(message)

        return message
