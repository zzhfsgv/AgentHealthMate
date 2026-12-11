
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.deps import get_current_user, get_db
from app.schemas import (
    ExerciseRecordCreate,
    ExerciseRecordOut,
    HeartRateRecordCreate,
    HeartRateRecordOut,
    SleepRecordCreate,
    SleepRecordOut,
    WeightRecordCreate,
    WeightRecordOut,
)
from app.services.health_service import HealthService


router = APIRouter(prefix="/health", tags=["health-data"])


def get_health_service(
    db: AsyncSession = Depends(get_db),
) -> HealthService:
    return HealthService(db)


def validate_date_range(
    start_date: date | None,
    end_date: date | None,
) -> None:
    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):
        raise HTTPException(
            status_code=422,
            detail="开始日期不能晚于结束日期。",
        )


# =========================
# 新增健康数据
# =========================

@router.post(
    "/sleep",
    response_model=SleepRecordOut,
    status_code=201,
)
async def create_sleep_record(
    body: SleepRecordCreate,
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    return await service.create_sleep_record(
        user_id=user.id,
        sleep_date=body.sleep_date,
        duration_hours=body.duration_hours,
        quality=body.quality,
    )


@router.post(
    "/weight",
    response_model=WeightRecordOut,
    status_code=201,
)
async def create_weight_record(
    body: WeightRecordCreate,
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    return await service.create_weight_record(
        user_id=user.id,
        recorded_at=body.recorded_at,
        weight_kg=body.weight_kg,
    )


@router.post(
    "/exercise",
    response_model=ExerciseRecordOut,
    status_code=201,
)
async def create_exercise_record(
    body: ExerciseRecordCreate,
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    return await service.create_exercise_record(
        user_id=user.id,
        exercise_type=body.exercise_type,
        duration_minutes=body.duration_minutes,
        calories=body.calories,
        recorded_at=body.recorded_at,
    )


@router.post(
    "/heart-rate",
    response_model=HeartRateRecordOut,
    status_code=201,
)
async def create_heart_rate_record(
    body: HeartRateRecordCreate,
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    return await service.create_heart_rate_record(
        user_id=user.id,
        recorded_at=body.recorded_at,
        heart_rate=body.heart_rate,
    )


# =========================
# 查询健康数据
# =========================

@router.get(
    "/sleep",
    response_model=list[SleepRecordOut],
)
async def list_sleep_records(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    validate_date_range(start_date, end_date)

    return await service.get_sleep_records(
        user_id=user.id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/weight",
    response_model=list[WeightRecordOut],
)
async def list_weight_records(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    validate_date_range(start_date, end_date)

    return await service.get_weight_records(
        user_id=user.id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/exercise",
    response_model=list[ExerciseRecordOut],
)
async def list_exercise_records(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    validate_date_range(start_date, end_date)

    return await service.get_exercise_records(
        user_id=user.id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/heart-rate",
    response_model=list[HeartRateRecordOut],
)
async def list_heart_rate_records(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    validate_date_range(start_date, end_date)

    return await service.get_heart_rate_records(
        user_id=user.id,
        start_date=start_date,
        end_date=end_date,
    )


# =========================
# 健康数据汇总
# =========================

@router.get("/summary")
async def get_health_summary(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    user: User = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    validate_date_range(start_date, end_date)

    return await service.get_health_summary(
        user_id=user.id,
        start_date=start_date,
        end_date=end_date,
    )
