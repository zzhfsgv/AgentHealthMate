
import asyncio

from sqlalchemy import select

from app.core.config import Settings
from app.db.models import User, create_session_factory
from app.services.health_service import HealthService


DEMO_EMAIL = "demo@healthmate.local"


async def test_health_service() -> None:
    settings = Settings()
    engine, session_factory = create_session_factory(
        settings.app_database_url
    )

    try:
        async with session_factory() as session:
            user = await session.scalar(
                select(User).where(User.email == DEMO_EMAIL)
            )

            if user is None:
                raise RuntimeError("演示用户不存在")

            service = HealthService(session)

            # 1. 查询四类健康数据
            sleep = await service.get_sleep_records(user.id)
            weight = await service.get_weight_records(user.id)
            exercise = await service.get_exercise_records(user.id)
            heart_rate = await service.get_heart_rate_records(user.id)

            results = {
                "睡眠": sleep,
                "体重": weight,
                "运动": exercise,
                "心率": heart_rate,
            }

            expected = {
                "睡眠": 30,
                "体重": 10,
                "运动": 35,
                "心率": 90,
            }

            print(f"测试用户：{user.email}\n")

            for name, records in results.items():
                print(f"{name}记录：{len(records)} 条")

                assert len(records) == expected[name]
                assert all(
                    record.user_id == user.id
                    for record in records
                )

            # 2. 验证时间排序
            assert [
                item.sleep_date for item in sleep
            ] == sorted(item.sleep_date for item in sleep)

            assert [
                item.recorded_at for item in weight
            ] == sorted(item.recorded_at for item in weight)

            assert [
                item.recorded_at for item in exercise
            ] == sorted(item.recorded_at for item in exercise)

            assert [
                item.recorded_at for item in heart_rate
            ] == sorted(item.recorded_at for item in heart_rate)

            print("\n四类数据的用户隔离检查：通过")
            print("四类数据的时间排序检查：通过")

            # 3. 测试健康数据统计
            summary = await service.get_health_summary(user.id)

            print("\n最近30天健康数据统计：")
            print(summary)

            assert summary["sleep"]["record_count"] == 30
            assert summary["weight"]["record_count"] == 10
            assert summary["exercise"]["record_count"] == 35
            assert summary["heart_rate"]["record_count"] == 90

            assert summary["sleep"]["avg_duration_hours"] is not None
            assert summary["weight"]["avg_weight_kg"] is not None
            assert summary["weight"]["weight_change_kg"] is not None
            assert summary["exercise"]["total_duration_minutes"] > 0
            assert summary["heart_rate"]["avg_heart_rate"] is not None

            print("\n健康数据统计检查：通过")
            print("HealthService 全部测试通过！")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(test_health_service())
