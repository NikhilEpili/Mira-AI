"""Create database tables (empty). Run from backend/: python scripts/init_db.py"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, engine


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database schema ready.")


if __name__ == "__main__":
    asyncio.run(main())