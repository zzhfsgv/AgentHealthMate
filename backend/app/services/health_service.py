
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    ExerciseRecord,
    HeartRateRecord,
    SleepRecord,
    WeightRecord,
)


class HealthService:
    """个人健康数据管理服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # =========================
    # 新增：睡眠记录
    # =========================

    async def create_sleep_record(
        self,
        user_id: str,
        sleep_date: date,
        duration_hours: float,
        quality: str,
    ) -> SleepRecord:
        record = SleepRecord(
            user_id=user_id,
            sleep_date=sleep_date,
            duration_hours=duration_hours,
            quality=quality,
        )

        try:
            self._db.add(record)
            await self._db.commit()
            await self._db.refresh(record)
            return record
        except Exception:
            await self._db.rollback()
            raise

    # =========================
    # 新增：体重记录
    # =========================

    async def create_weight_record(
        self,
        user_id: str,
        recorded_at: datetime,
        weight_kg: float,
    ) -> WeightRecord:
        record = WeightRecord(
            user_id=user_id,
            recorded_at=recorded_at,
            weight_kg=weight_kg,
        )

        try:
            self._db.add(record)
            await self._db.commit()
            await self._db.refresh(record)
            return record
        except Exception:
            await self._db.rollback()
            raise

    # =========================
    # 新增：运动记录
    # =========================

    async def create_exercise_record(
        self,
        user_id: str,
        exercise_type: str,
        duration_minutes: int,
        calories: float | None,
        recorded_at: datetime,
    ) -> ExerciseRecord:
        record = ExerciseRecord(
            user_id=user_id,
            exercise_type=exercise_type,
            duration_minutes=duration_minutes,
            calories=calories,
            recorded_at=recorded_at,
        )

        try:
            self._db.add(record)
            await self._db.commit()
            await self._db.refresh(record)
            return record
        except Exception:
            await self._db.rollback()
            raise

    # =========================
    # 新增：心率记录
    # =========================

    async def create_heart_rate_record(
        self,
        user_id: str,
        recorded_at: datetime,
        heart_rate: int,
    ) -> HeartRateRecord:
        record = HeartRateRecord(
            user_id=user_id,
            recorded_at=recorded_at,
            heart_rate=heart_rate,
        )

        try:
            self._db.add(record)
            await self._db.commit()
            await self._db.refresh(record)
            return record
        except Exception:
            await self._db.rollback()
            raise

    # =========================
    # 查询：睡眠记录
    # =========================

    async def get_sleep_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[SleepRecord]:
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期。")

        statement = (
            select(SleepRecord)
            .where(
                SleepRecord.user_id == user_id,
                SleepRecord.sleep_date >= start_date,
                SleepRecord.sleep_date <= end_date,
            )
            .order_by(SleepRecord.sleep_date.asc())
        )

        result = await self._db.scalars(statement)
        return list(result.all())

    # =========================
    # 查询：体重记录
    # =========================

    async def get_weight_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[WeightRecord]:
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期。")

        start_time = datetime.combine(
            start_date,
            time.min,
            tzinfo=timezone.utc,
        )
        end_time = datetime.combine(
            end_date + timedelta(days=1),
            time.min,
            tzinfo=timezone.utc,
        )

        statement = (
            select(WeightRecord)
            .where(
                WeightRecord.user_id == user_id,
                WeightRecord.recorded_at >= start_time,
                WeightRecord.recorded_at < end_time,
            )
            .order_by(WeightRecord.recorded_at.asc())
        )

        result = await self._db.scalars(statement)
        return list(result.all())

    # =========================
    # 查询：运动记录
    # =========================

    async def get_exercise_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[ExerciseRecord]:
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期。")

        start_time = datetime.combine(
            start_date,
            time.min,
            tzinfo=timezone.utc,
        )
        end_time = datetime.combine(
            end_date + timedelta(days=1),
            time.min,
            tzinfo=timezone.utc,
        )

        statement = (
            select(ExerciseRecord)
            .where(
                ExerciseRecord.user_id == user_id,
                ExerciseRecord.recorded_at >= start_time,
                ExerciseRecord.recorded_at < end_time,
            )
            .order_by(ExerciseRecord.recorded_at.asc())
        )

        result = await self._db.scalars(statement)
        return list(result.all())

    # =========================
    # 查询：心率记录
    # =========================

    async def get_heart_rate_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[HeartRateRecord]:
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期。")

        start_time = datetime.combine(
            start_date,
            time.min,
            tzinfo=timezone.utc,
        )
        end_time = datetime.combine(
            end_date + timedelta(days=1),
            time.min,
            tzinfo=timezone.utc,
        )

        statement = (
            select(HeartRateRecord)
            .where(
                HeartRateRecord.user_id == user_id,
                HeartRateRecord.recorded_at >= start_time,
                HeartRateRecord.recorded_at < end_time,
            )
            .order_by(HeartRateRecord.recorded_at.asc())
        )

        result = await self._db.scalars(statement)
        return list(result.all())

    # =========================
    # 汇总：个人健康数据
    # =========================

    async def get_health_summary(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期。")

        sleep_records = await self.get_sleep_records(
            user_id, start_date, end_date
        )
        weight_records = await self.get_weight_records(
            user_id, start_date, end_date
        )
        exercise_records = await self.get_exercise_records(
            user_id, start_date, end_date
        )
        heart_rate_records = await self.get_heart_rate_records(
            user_id, start_date, end_date
        )

        avg_sleep_hours = (
            round(
                sum(item.duration_hours for item in sleep_records)
                / len(sleep_records),
                2,
            )
            if sleep_records else None
        )

        avg_weight_kg = (
            round(
                sum(item.weight_kg for item in weight_records)
                / len(weight_records),
                2,
            )
            if weight_records else None
        )

        weight_change_kg = (
            round(
                weight_records[-1].weight_kg
                - weight_records[0].weight_kg,
                2,
            )
            if len(weight_records) >= 2 else None
        )

        total_exercise_minutes = sum(
            item.duration_minutes for item in exercise_records
        )

        avg_heart_rate = (
            round(
                sum(item.heart_rate for item in heart_rate_records)
                / len(heart_rate_records),
                2,
            )
            if heart_rate_records else None
        )

        return {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
            "sleep": {
                "record_count": len(sleep_records),
                "avg_duration_hours": avg_sleep_hours,
            },
            "weight": {
                "record_count": len(weight_records),
                "avg_weight_kg": avg_weight_kg,
                "weight_change_kg": weight_change_kg,
            },
            "exercise": {
                "record_count": len(exercise_records),
                "total_duration_minutes": total_exercise_minutes,
            },
            "heart_rate": {
                "record_count": len(heart_rate_records),
                "avg_heart_rate": avg_heart_rate,
            },
        }
