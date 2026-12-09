
import asyncio
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select, func

from app.core.config import Settings
from app.db.models import (
    User,
    SleepRecord,
    WeightRecord,
    ExerciseRecord,
    HeartRateRecord,
    create_session_factory,
)


EMAIL = "demo_agent2@test.com"


async def main():
    settings = Settings()
    engine, session_factory = create_session_factory(
        settings.app_database_url
    )

    today = date.today()
    start_date = today - timedelta(days=29)

    try:
        async with session_factory() as db:
            # 1. 查找测试用户
            user = await db.scalar(
                select(User).where(User.email == EMAIL)
            )

            if user is None:
                print(f"没有找到用户：{EMAIL}")
                return

            user_id = user.id
            print(f"已找到测试用户：{EMAIL}")
            print(f"user_id：{user_id}")
            print(f"测试日期：{start_date} 至 {today}")

            # 2. 检查最近30天是否已经存在数据
            start_time = datetime.combine(
                start_date, time.min, tzinfo=timezone.utc
            )
            end_time = datetime.combine(
                today + timedelta(days=1),
                time.min,
                tzinfo=timezone.utc,
            )

            checks = [
                (
                    "睡眠",
                    SleepRecord,
                    SleepRecord.sleep_date >= start_date,
                    SleepRecord.sleep_date <= today,
                ),
                (
                    "体重",
                    WeightRecord,
                    WeightRecord.recorded_at >= start_time,
                    WeightRecord.recorded_at < end_time,
                ),
                (
                    "运动",
                    ExerciseRecord,
                    ExerciseRecord.recorded_at >= start_time,
                    ExerciseRecord.recorded_at < end_time,
                ),
                (
                    "心率",
                    HeartRateRecord,
                    HeartRateRecord.recorded_at >= start_time,
                    HeartRateRecord.recorded_at < end_time,
                ),
            ]

            for name, model, condition1, condition2 in checks:
                count = await db.scalar(
                    select(func.count(model.id)).where(
                        model.user_id == user_id,
                        condition1,
                        condition2,
                    )
                )

                if count and count > 0:
                    print(
                        f"\n检测到最近30天已有{name}记录（{count}条）。"
                    )
                    print("为避免重复插入或覆盖已有数据，本次未写入任何数据。")
                    return

            # 3. 生成模拟睡眠数据：每天一条
            sleep_records = []

            for i in range(30):
                record_date = start_date + timedelta(days=i)

                duration = [
                    7.2, 7.5, 6.8, 8.0, 7.1,
                    6.5, 7.8, 7.4, 6.9, 7.6,
                ][i % 10]

                quality = (
                    "good" if duration >= 7.5
                    else "fair" if duration >= 7
                    else "poor"
                )

                sleep_records.append(
                    SleepRecord(
                        user_id=user_id,
                        sleep_date=record_date,
                        duration_hours=duration,
                        quality=quality,
                    )
                )

            # 4. 生成模拟体重数据：每3天一条，共10条
            weight_records = []

            for i in range(10):
                record_date = start_date + timedelta(days=i * 3)
                weight_records.append(
                    WeightRecord(
                        user_id=user_id,
                        recorded_at=datetime.combine(
                            record_date,
                            time(8, 0),
                            tzinfo=timezone.utc,
                        ),
                        weight_kg=60.0 - i * 0.15,
                    )
                )

            # 5. 生成模拟运动数据：共10条
            exercise_records = []

            exercise_samples = [
                ("跑步", 30, 220),
                ("步行", 45, 150),
                ("骑行", 40, 260),
                ("跑步", 35, 250),
                ("步行", 50, 170),
                ("瑜伽", 30, 100),
                ("骑行", 45, 290),
                ("跑步", 25, 190),
                ("步行", 40, 140),
                ("瑜伽", 35, 120),
            ]

            exercise_days = [1, 3, 5, 8, 11, 14, 17, 20, 24, 27]

            for day_offset, sample in zip(
                exercise_days, exercise_samples
            ):
                exercise_type, duration, calories = sample
                record_date = start_date + timedelta(days=day_offset)

                exercise_records.append(
                    ExerciseRecord(
                        user_id=user_id,
                        exercise_type=exercise_type,
                        duration_minutes=duration,
                        calories=calories,
                        recorded_at=datetime.combine(
                            record_date,
                            time(18, 0),
                            tzinfo=timezone.utc,
                        ),
                    )
                )

            # 6. 生成模拟心率数据：每天一条
            heart_rate_records = []

            for i in range(30):
                record_date = start_date + timedelta(days=i)
                heart_rate = 68 + (i % 7) * 2

                heart_rate_records.append(
                    HeartRateRecord(
                        user_id=user_id,
                        recorded_at=datetime.combine(
                            record_date,
                            time(9, 0),
                            tzinfo=timezone.utc,
                        ),
                        heart_rate=heart_rate,
                    )
                )

            # 7. 写入数据库
            db.add_all(
                sleep_records
                + weight_records
                + exercise_records
                + heart_rate_records
            )

            await db.commit()

            print("\n模拟数据写入成功！")
            print(f"睡眠记录：{len(sleep_records)} 条")
            print(f"体重记录：{len(weight_records)} 条")
            print(f"运动记录：{len(exercise_records)} 条")
            print(f"心率记录：{len(heart_rate_records)} 条")
            print(
                f"总计：{len(sleep_records) + len(weight_records) + len(exercise_records) + len(heart_rate_records)} 条"
            )

    except Exception:
        raise

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
