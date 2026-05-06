from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from dto.dummy_login_dto import DummyLoginRequest
from entities.user_entity import User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def getUserByEmail(self, email: str) -> User | None:
        query = select(User).where(User.email == email).limit(1)
        result = await self.session.execute(query)

        return result.scalar_one_or_none()

    async def createOneFromRegister(self, email: str, hashed_password: str, role: str) -> User:
        new_user = User(
            email=email,
            password=hashed_password,
            role=role
        )
        self.session.add(new_user)
        await self.session.commit()
        await self.session.refresh(new_user)
        
        return new_user

    async def userExistsByEmail(self, email: str) -> bool:
        query = select(exists().where(User.email == email))
        result = await self.session.execute(query)

        return result.scalar()

    async def userExistsByRole(self, role: str) -> bool:
        query = select(exists().where(User.role == role))
        result = await self.session.execute(query)
        
        return result.scalar()
    
    async def getIdByRole(self, role: str) -> UUID:
        query = select(User.id).where(User.role == role).limit(1)
        result = await self.session.execute(query)
        
        return result.scalar()

    async def createOne(self, payload: DummyLoginRequest) -> User:
        new_user = User(role=payload.role)
        self.session.add(new_user)
        await self.session.commit()
        await self.session.refresh(new_user)
        
        return new_user