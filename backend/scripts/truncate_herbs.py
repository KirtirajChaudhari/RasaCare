import asyncio
from sqlalchemy import text
from app.database_async import AsyncSessionLocal

async def main():
    async with AsyncSessionLocal() as session:
        await session.execute(text("TRUNCATE TABLE herbs RESTART IDENTITY CASCADE"))
        await session.commit()

if __name__ == "__main__":
    asyncio.run(main())
    print("herbs table truncated")
