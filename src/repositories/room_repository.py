from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from dto.create_room_dto import CreateRoomRequest
from entities.room_entity import Room


class RoomRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def existsById(self, id: UUID) -> bool:
        query = select(exists().where(Room.id == id))
        result = await self.session.execute(query)

        return result.scalar()

    async def getAll(self) -> list[Room]:
        query = select(Room)
        result = await self.session.execute(query)
        return result.scalars().all()
    
    async def createOne(self, payload: CreateRoomRequest, owner_id: str) -> Room:
        new_room = Room(
            name=payload.name, 
            description=payload.description, 
            capacity=payload.capacity,
            owner_id=owner_id
        )

        self.session.add(new_room)
        await self.session.commit()
        await self.session.refresh(new_room)

        return new_room