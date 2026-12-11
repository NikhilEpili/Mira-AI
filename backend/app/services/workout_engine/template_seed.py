from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.exercise import SplitTemplate
from app.services.workout_engine.templates import system_template_definitions


async def ensure_split_templates_seeded(db: AsyncSession) -> int:
    existing = await db.execute(select(SplitTemplate.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return 0
    definitions = system_template_definitions()
    for row in definitions:
        db.add(
            SplitTemplate(
                template_key=row["template_key"],
                name=row["name"],
                goal=row["goal"],
                days_per_week=row["days_per_week"],
                split_type=row["split_type"],
                definition=row["definition"],
                is_system=True,
            )
        )
    await db.flush()
    return len(definitions)