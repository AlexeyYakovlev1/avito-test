import asyncio
from lib.db_lib import AsyncSessionLocal
from entities.user_entity import User, UserRoleEnum
from entities.room_entity import Room
from uuid import uuid4 as generate_uuid

import bcrypt

async def seed():
    async with AsyncSessionLocal() as session:
        # Создаём пользователей
        admin_id = generate_uuid()

        admin_password = "super_puper_secret_admin"
        admin_password_hashed = bcrypt.hashpw(admin_password.encode("utf-8"), bcrypt.gensalt())
        admin_password_hashed_str = admin_password_hashed.decode("utf-8")
        
        user_password = "super_puper_secret_user"
        user_password_hashed = bcrypt.hashpw(user_password.encode("utf-8"), bcrypt.gensalt())
        user_password_hashed_str = user_password_hashed.decode("utf-8")

        admin = User(
            id=admin_id, 
            role=UserRoleEnum.ADMIN, 
            email="admin@example.com", 
            password=admin_password_hashed_str
        )
        user = User(
            role=UserRoleEnum.USER, 
            email="user@test.com", 
            password=user_password_hashed_str
        )
        session.add_all([admin, user])

        # Создаём комнаты
        room1 = Room(name="Room_1", capacity=10, owner_id=admin_id)
        room2 = Room(name="Room_2", capacity=5, owner_id=admin_id)
        session.add_all([room1, room2])

        await session.commit()
        print("Seed completed!")

asyncio.run(seed())