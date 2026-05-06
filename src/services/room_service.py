from dto.create_room_dto import CreateRoomRequest
from entities.room_entity import Room
from repositories.room_repository import RoomRepository


class RoomService:
    def __init__(self, room_repository: RoomRepository):
        self.room_repository = room_repository

    async def getAll(self) -> list[Room]:
        all_rooms = await self.room_repository.getAll()
        
        return all_rooms
    
    async def createOne(self, payload: CreateRoomRequest, owner_id: str) -> Room:
        new_room = await self.room_repository.createOne(payload, owner_id)

        return new_room