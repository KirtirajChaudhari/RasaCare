import asyncio
from sqlalchemy import select, func
from app.database_async import AsyncSessionLocal
from app.models.herb import Herb

async def main():
    async with AsyncSessionLocal() as session:
        count = (await session.execute(select(func.count()).select_from(Herb))).scalar_one()
        names = (await session.execute(select(Herb.name).order_by(Herb.name).limit(20))).scalars().all()
    print("count:", count)
    print("first20:")
    for name in names:
        print(name)

if __name__ == "__main__":
    asyncio.run(main())
