from uuid import UUID

from fastapi import status

from dto.create_schedule_dto import CreateScheduleRequest
from exception import AppException
from repositories.room_repository import RoomRepository
from repositories.schedule_repository import ScheduleRepository


class ScheduleService:
    def __init__(self, schedule_repository: ScheduleRepository, room_repository: RoomRepository):
        self.schedule_repository = schedule_repository
        self.room_repository = room_repository

    async def createOne(self, payload: CreateScheduleRequest, room_id: UUID):
        # Проверяем существование комнаты
        roomExists = await self.room_repository.existsById(room_id)
        if roomExists is False:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND, 
                code="ROOM_NOT_FOUND", 
                message="room not found"
            )

        # Проверяем существует ли расписание для текущей комнаты
        schedule_exists = await self.schedule_repository.existsByRoomId(room_id)
        if schedule_exists is True:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT, 
                code="SCHEDULE_EXISTS", 
                message="schedule exists"
            )
        
        # Создаем новое расписание
        new_schedule = await self.schedule_repository.createOne(payload, room_id)

        return new_schedule