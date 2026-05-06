from unittest.mock import AsyncMock
from uuid import UUID
from uuid import uuid4 as generate_uuid

import pytest
from fastapi import status

from dto.create_schedule_dto import CreateScheduleRequest
from entities.schedule_entity import Schedule
from exception import AppException
from services.schedule_service import ScheduleService


@pytest.fixture
def schedule_service():
    schedule_repository = AsyncMock()
    room_repository = AsyncMock()
    return ScheduleService(schedule_repository, room_repository)

# Создаем расписание (все проверки проходят, все валидно)
@pytest.mark.asyncio
async def test_create_schedule_valid(schedule_service):
    payload = CreateScheduleRequest(
        daysOfWeek=[1,2,3,4,5,6,7],
        startTime="10:00",
        endTime="11:00"
    )

    room_id = generate_uuid()

    new_schedule = Schedule(
        id = generate_uuid(),
        room_id = room_id,
        days_of_week = payload.daysOfWeek,
        start_time = payload.startTime,
        end_time = payload.endTime
    )

    schedule_service.room_repository.existsById.return_value = True
    schedule_service.schedule_repository.existsByRoomId.return_value = False
    schedule_service.schedule_repository.createOne.return_value = new_schedule

    result = await schedule_service.createOne(payload, room_id)

    assert isinstance(result.id, UUID)
    assert str(result.room_id) == str(room_id)

# При создании расписания комнаты не существует
@pytest.mark.asyncio
async def test_create_schedule_room_not_found(schedule_service):
    payload = CreateScheduleRequest(
        daysOfWeek=[1,2,3,4,5,6,7],
        startTime="10:00",
        endTime="11:00"
    )

    room_id = generate_uuid()

    schedule_service.room_repository.existsById.return_value = False
    
    with pytest.raises(AppException) as exc:
        await schedule_service.createOne(payload, room_id)

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc.value.code == "ROOM_NOT_FOUND"
    assert exc.value.message == "room not found"

    schedule_service.schedule_repository.createOne.assert_not_called()

# При создании расписания оно уже существует
@pytest.mark.asyncio
async def test_create_schedule_exists(schedule_service):
    payload = CreateScheduleRequest(
        daysOfWeek=[1,2,3,4,5,6,7],
        startTime="10:00",
        endTime="11:00"
    )

    room_id = generate_uuid()

    schedule_service.room_repository.existsById.return_value = True
    schedule_service.schedule_repository.existsByRoomId.return_value = True
    
    with pytest.raises(AppException) as exc:
        await schedule_service.createOne(payload, room_id)

    assert exc.value.status_code == status.HTTP_409_CONFLICT
    assert exc.value.code == "SCHEDULE_EXISTS"
    assert exc.value.message == "schedule exists"

    schedule_service.schedule_repository.createOne.assert_not_called()