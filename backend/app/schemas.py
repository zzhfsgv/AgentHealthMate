
from datetime import date, datetime, timezone
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


# =========================
# 用户认证
# =========================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


# 兼容当前 auth.py 的 Credentials 引用
class Credentials(RegisterRequest):
    pass


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr


# =========================
# 数据库连接
# =========================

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


# =========================
# 会话与聊天
# =========================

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


# =========================
# 健康数据：睡眠
# =========================

class SleepRecordCreate(BaseModel):
    sleep_date: date
    duration_hours: float = Field(gt=0, le=24)
    quality: str = Field(min_length=1, max_length=30)

    @field_validator("quality")
    @classmethod
    def validate_quality(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Sleep quality cannot be empty.")

        return value


class SleepRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    sleep_date: date
    duration_hours: float
    quality: str
    created_at: datetime


# =========================
# 健康数据：体重
# =========================

class WeightRecordCreate(BaseModel):
    recorded_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    weight_kg: float = Field(gt=0, le=500)


class WeightRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    recorded_at: datetime
    weight_kg: float
    created_at: datetime


# =========================
# 健康数据：运动
# =========================

class ExerciseRecordCreate(BaseModel):
    exercise_type: str = Field(min_length=1, max_length=50)
    duration_minutes: int = Field(gt=0, le=1440)
    calories: float | None = Field(default=None, ge=0, le=10000)
    recorded_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @field_validator("exercise_type")
    @classmethod
    def validate_exercise_type(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Exercise type cannot be empty.")

        return value


class ExerciseRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    exercise_type: str
    duration_minutes: int
    calories: float | None
    recorded_at: datetime
    created_at: datetime


# =========================
# 健康数据：心率
# =========================

class HeartRateRecordCreate(BaseModel):
    recorded_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    heart_rate: int = Field(ge=20, le=300)


class HeartRateRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    recorded_at: datetime
    heart_rate: int
    created_at: datetime
