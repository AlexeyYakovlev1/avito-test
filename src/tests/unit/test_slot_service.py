from datetime import date, datetime
from unittest.mock import AsyncMock
from uuid import UUID
from uuid import uuid4 as generate_uuid

import pytest
from fastapi import status

from dto.create_schedule_dto import CreateScheduleRequest
from entities.schedule_entity import Schedule
from entities.slot_entity import Slot
from exception import AppException
from services.slot_service import SlotService


@pytest.fixture
def slot_service():
    slot_repository = AsyncMock()
    room_repository = AsyncMock()
    schedule_repository = AsyncMock()
    return SlotService(slot_repository, schedule_repository, room_repository)

# получаем слоты существующего расписания по дате
@pytest.mark.asyncio
async def test_get_by_day_of_week(slot_service):
    date_obj = date.fromisoformat("2026-03-23") # понедельник - 1
    room_id = generate_uuid()
    schedule_id = generate_uuid()

    current_schedule = Schedule(
        id=schedule_id,
        room_id = generate_uuid(),
        days_of_week = [1,2],
        start_time = "10:00",
        end_time = "11:00"
    )

    # слоты под current_schedule (всего 4):
    # понедельник 1: 10:00-10:30, 10:30-11:00
    # вторник 2: 10:00-10:30, 10:30-11:00
    # для текущей даты подходят 2 слота: понедельник 1

    match_slots = [
        (
            Slot(
                id=generate_uuid(), 
                schedule_id=schedule_id, 
                start_time=datetime.combine(date_obj, datetime.strptime("10:00", "%H:%M").time()),
                end_time=datetime.combine(date_obj, datetime.strptime("10:30", "%H:%M").time())
            ), 
            room_id
        ),
        (
            Slot(
                id=generate_uuid(), 
                schedule_id=schedule_id, 
                start_time=datetime.combine(date_obj, datetime.strptime("10:30", "%H:%M").time()),
                end_time=datetime.combine(date_obj, datetime.strptime("11:00", "%H:%M").time())
            ), 
            room_id
        )
    ]

    slot_service.room_repository.existsById.return_value = True
    slot_service.schedule_repository.existsByRoomId.return_value = True
    slot_service.schedule_repository.getByRoomId.return_value = current_schedule
    slot_service.slot_repository.getByScheduleIdAndDate.return_value = match_slots

    result = await slot_service.getByDayOfWeek(date_obj, room_id)

    assert len(result) == len(match_slots)

    for slot in result:
        assert isinstance(slot.room_id, UUID) and isinstance(slot.start_time, datetime)

# не получаем слоты (комнаты не существует)
@pytest.mark.asyncio
async def test_get_slots_room_not_found(slot_service):
    date_obj = date.fromisoformat("2026-03-23") # понедельник - 1
    room_id = generate_uuid()
    
    slot_service.room_repository.existsById.return_value = False

    with pytest.raises(AppException) as exc:
        await slot_service.getByDayOfWeek(date_obj, room_id)

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc.value.code == "ROOM_NOT_FOUND"
    assert exc.value.message == "room not found"

    slot_service.schedule_repository.existsByRoomId.assert_not_called()
    slot_service.schedule_repository.getByRoomId.assert_not_called()
    slot_service.slot_repository.getByScheduleIdAndDate.assert_not_called()

# получаем пустой массив комнат (расписание не существует)
@pytest.mark.asyncio
async def test_get_slots_schedule_not_found(slot_service):
    date_obj = date.fromisoformat("2026-03-23") # понедельник - 1
    room_id = generate_uuid()
    
    slot_service.room_repository.existsById.return_value = True
    slot_service.schedule_repository.existsByRoomId.return_value = False

    result = await slot_service.getByDayOfWeek(date_obj, room_id)

    assert len(result) == 0

    slot_service.schedule_repository.getByRoomId.assert_not_called()
    slot_service.slot_repository.getByScheduleIdAndDate.assert_not_called()

# получаем слоты по расписанию 
def test_get_slots_by_schedule(slot_service):
    payload = CreateScheduleRequest(
        daysOfWeek=[1,2,3],
        startTime="10:00",
        endTime="10:30"
    )
    schedule_id = generate_uuid()

    # 1,2,3
    # 1 - 10:00-10:30
    # 2 - 10:00-10:30
    # 3 - 10:00-10:30

    result = slot_service.getSlotsBySchedule(payload, schedule_id)

    assert len(result) == 3
    for slot in result:
        assert slot["schedule_id"] == schedule_id