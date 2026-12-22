from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fitness import FitnessProfile, WorkoutPlan, WorkoutSession
from app.models.user import ROLE_CLIENT, ROLE_TRAINER, User
from app.security import hash_password, new_invite_code
from app.services.workout_engine.catalog import ensure_exercises_seeded
from app.services.workout_engine.template_seed import ensure_split_templates_seeded
from app.services.workout_generator import build_plan_payload

DEMO_PASSWORD = "MiraDemo123!"


async def seed_catalog_and_templates(db: AsyncSession) -> None:
    await ensure_exercises_seeded(db)
    await ensure_split_templates_seeded(db)


async def seed_demo_users(db: AsyncSession) -> None:
    existing = await db.execute(select(User.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return

    trainer = User(
        email="trainer@mira.demo",
        hashed_password=hash_password(DEMO_PASSWORD),
        display_name="Coach Morgan",
        role=ROLE_TRAINER,
        invite_code=new_invite_code(),
    )
    db.add(trainer)
    await db.flush()

    clients_spec = [
        {
            "email": "alex@mira.demo",
            "display_name": "Alex Rivera",
            "profile": dict(
                age=28,
                fitness_level="intermediate",
                primary_goal="muscle_gain",
                weekly_workout_days=4,
                training_environment="gym",
                equipment_available=["barbell", "dumbbells", "cable machine"],
                diet_type="non_vegetarian",
                allergies="shellfish",
                food_exclusions=None,
                weight_kg=78.0,
            ),
        },
        {
            "email": "sarah@mira.demo",
            "display_name": "Sarah Chen",
            "profile": dict(
                age=34,
                fitness_level="beginner",
                primary_goal="weight_loss",
                weekly_workout_days=3,
                training_environment="home",
                equipment_available=["resistance bands", "yoga mat"],
                diet_type="vegetarian",
                allergies=None,
                food_exclusions="mushroom",
                weight_kg=64.0,
            ),
        },
    ]

    for spec in clients_spec:
        client = User(
            email=spec["email"],
            hashed_password=hash_password(DEMO_PASSWORD),
            display_name=spec["display_name"],
            role=ROLE_CLIENT,
            trainer_id=trainer.id,
        )
        db.add(client)
        await db.flush()

        profile = FitnessProfile(user_id=client.id, **spec["profile"])
        db.add(profile)
        await db.flush()

        title, description, focus, schedule, sessions = build_plan_payload(
            profile.primary_goal,
            profile.fitness_level,
            profile.weekly_workout_days,
            training_environment=profile.training_environment,
            equipment_available=profile.equipment_available,
        )
        if spec["email"] == "sarah@mira.demo":
            title = "MIRA Home Metabolic — 3 days/week"

        plan = WorkoutPlan(
            user_id=client.id,
            assigned_by_trainer_id=trainer.id,
            title=title,
            description=description,
            focus=focus,
            schedule=schedule,
            is_active=True,
            is_published=True,
        )
        db.add(plan)
        await db.flush()
        for day_label, exercises in sessions:
            if profile.training_environment == "home":
                exercises = exercises[:3]
            db.add(WorkoutSession(plan_id=plan.id, day_label=day_label, exercises=exercises))

    await db.commit()