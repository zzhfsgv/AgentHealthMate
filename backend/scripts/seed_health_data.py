
import asyncio
import random
import secrets
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import delete, select

from app.core.config import Settings
from app.core.security import PasswordHasher
from app.db.models import (
    ExerciseRecord,
    HeartRateRecord,
    SleepRecord,
    User,
    WeightRecord,
    create_session_factory,
)


DEMO_EMAIL = "demo@healthmate.local"

# 固定随机种子：每次运行生成相同规律的模拟数据
random.seed(42)


async def seed_health_data() -> None:
    settings = Settings()
    engine, session_factory = create_session_factory(
        settings.app_database_url
    )

    try:
        async with session_factory() as session:
            # 1. 查询演示用户，不存在则创建
            user = await session.scalar(
                select(User).where(User.email == DEMO_EMAIL)
            )

            if user is None:
                # 随机生成密码哈希，不在代码或终端中暴露明文密码
                random_password = secrets.token_urlsafe(32)

                user = User(
                    email=DEMO_EMAIL,
                    password_hash=PasswordHasher().hash(random_password),
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)

                print(f"已创建演示用户：{user.email}")
            else:
                print(f"使用已有演示用户：{user.email}")

            user_id = user.id

            # 2. 只清理该演示用户之前的健康数据
            health_models = [
                SleepRecord,
                WeightRecord,
                ExerciseRecord,
                HeartRateRecord,
            ]

            for model in health_models:
                await session.execute(
                    delete(model).where(model.user_id == user_id)
                )

            await session.commit()

            # 3. 生成最近30天的模拟数据
            today = date.today()

            sleep_records = []
            weight_records = []
            exercise_records = []
            heart_rate_records = []

            current_weight = 65.0

            for offset in range(29, -1, -1):
                record_date = today - timedelta(days=offset)

                # 睡眠：每天一条
                sleep_records.append(
                    SleepRecord(
                        user_id=user_id,
                        sleep_date=record_date,
                        duration_hours=round(
                            random.uniform(5.5, 9.0), 1
                        ),
                        quality=random.choice(
                            ["poor", "fair", "good", "excellent"]
                        ),
                    )
                )

                # 体重：每3天记录一次
                if offset % 3 == 0:
                    current_weight += random.uniform(-0.15, 0.10)

                    weight_records.append(
                        WeightRecord(
                            user_id=user_id,
                            recorded_at=datetime.combine(
                                record_date,
                                time(8, 0),
                                tzinfo=timezone.utc,
                            ),
                            weight_kg=round(current_weight, 1),
                        )
                    )

                # 运动：每天随机0到2条
                for _ in range(random.randint(0, 2)):
                    exercise_records.append(
                        ExerciseRecord(
                            user_id=user_id,
                            exercise_type=random.choice(
                                ["running", "walking", "cycling", "swimming"]
                            ),
                            duration_minutes=random.randint(15, 90),
                            calories=round(
                                random.uniform(80, 500), 1
                            ),
                            recorded_at=datetime.combine(
                                record_date,
                                time(
                                    random.randint(8, 19),
                                    0,
                                    tzinfo=timezone.utc,
                                ),
                            ),
                        )
                    )

                # 心率：每天早、中、晚各一条
                for hour in [8, 14, 20]:
                    heart_rate_records.append(
                        HeartRateRecord(
                            user_id=user_id,
                            recorded_at=datetime.combine(
                                record_date,
                                time(hour, 0),
                                tzinfo=timezone.utc,
                            ),
                            heart_rate=random.randint(60, 100),
                        )
                    )

            # 4. 批量写入数据库
            session.add_all(
                sleep_records
                + weight_records
                + exercise_records
                + heart_rate_records
            )

            await session.commit()

            # 5. 输出各表写入数量
            print("\n健康数据初始化完成！")
            print(f"演示用户：{DEMO_EMAIL}")
            print(f"用户ID：{user_id}")
            print(f"睡眠记录：{len(sleep_records)} 条")
            print(f"体重记录：{len(weight_records)} 条")
            print(f"运动记录：{len(exercise_records)} 条")
            print(f"心率记录：{len(heart_rate_records)} 条")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_health_data())
