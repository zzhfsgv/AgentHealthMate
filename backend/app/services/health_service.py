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
    """个人健康数据查询服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_sleep_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[SleepRecord]:
        """查询指定用户在日期范围内的睡眠记录。"""

        # 默认查询最近30天
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期")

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


    async def get_weight_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[WeightRecord]:
        """查询指定用户在日期范围内的体重记录。"""

        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期")

        start_time = datetime.combine(
            start_date, time.min, tzinfo=timezone.utc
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

    async def get_exercise_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[ExerciseRecord]:
        """查询指定用户在日期范围内的运动记录。"""

        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期")

        start_time = datetime.combine(
            start_date, time.min, tzinfo=timezone.utc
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

    async def get_heart_rate_records(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[HeartRateRecord]:
        """查询指定用户在日期范围内的心率记录。"""

        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期")

        start_time = datetime.combine(
            start_date, time.min, tzinfo=timezone.utc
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

    async def get_health_summary(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """统计指定用户在日期范围内的健康数据。"""

        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=29)

        if start_date > end_date:
            raise ValueError("开始日期不能晚于结束日期")

        # 1. 查询四类健康数据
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

        # 2. 计算平均睡眠时长
        avg_sleep_hours = (
            round(
                sum(item.duration_hours for item in sleep_records)
                / len(sleep_records),
                2,
            )
            if sleep_records else None
        )

        # 3. 计算平均体重和体重变化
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

        # 4. 计算累计运动时长
        total_exercise_minutes = sum(
            item.duration_minutes for item in exercise_records
        )

        # 5. 计算平均心率
        avg_heart_rate = (
            round(
                sum(item.heart_rate for item in heart_rate_records)
                / len(heart_rate_records),
                2,
            )
            if heart_rate_records else None
        )

        # 6. 返回结构化统计结果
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
