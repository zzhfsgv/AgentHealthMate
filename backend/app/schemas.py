
from datetime import datetime
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


# 兼容当前 auth.py 的 Credentials 引用。
# 完成 Router 拆分后可以删除。
class Credentials(RegisterRequest):
    pass


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr


class ConnectionTest(BaseModel):
    url: str = Field(min_length=8, max_length=2000)


class ConnectionCreate(ConnectionTest):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Connection name cannot be empty.")

        return value


class ConnectionOut(BaseModel):
    """Never exposes the URL because it may contain credentials."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    db_type: str
    created_at: datetime


class ConnectionTestOut(BaseModel):
    ok: bool = True
    schema_preview: str


class SessionCreate(BaseModel):
    connection_id: str | None = None


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str | None = None
    title: str
    created_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    id: str
    session_id: str
    seq: int
    role: str
    content: str
    query: str | None = None
    result: dict[str, Any] | None = Field(
        default=None,
        validation_alias="result_json",
    )
    attempts: list[dict[str, Any]] | None = Field(
        default=None,
        validation_alias="attempts_json",
    )
    status: str
    created_at: datetime


class SessionDetail(SessionOut):
    messages: list[MessageOut]


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty.")

        return value
