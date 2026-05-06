from unittest.mock import AsyncMock
from uuid import UUID
from uuid import uuid4 as generate_uuid

import pytest

from dto.create_room_dto import CreateRoomRequest
from entities.room_entity import Room
from services.room_service import RoomService


@pytest.fixture
def room_service():
    room_repository = AsyncMock()
    return RoomService(room_repository)

# Создаем комнату
@pytest.mark.asyncio
async def test_create_room_valid(room_service):
    room_name = "name"
    room_id = generate_uuid()
    owner_id = generate_uuid()
    payload = CreateRoomRequest(name=room_name, description="description", capacity=10)

    new_room = Room(
        id = room_id,
        name = payload.name,
        description = payload.description,
        capacity = payload.capacity,
        owner_id = owner_id
    )
    
    room_service.room_repository.createOne.return_value = new_room

    result = await room_service.createOne(payload, owner_id)

    assert str(result.id) == str(room_id)
    assert result.name == room_name

# Добавляем несколько комнат и получаем их
@pytest.mark.asyncio
async def test_get_all_rooms(room_service):
    COUNT = 2

    rooms = []

    for i in range(COUNT):
        room_name = f"name{i}"
        room_id = generate_uuid()
        owner_id = generate_uuid()

        payload = CreateRoomRequest(name=room_name)

        rooms.append(Room(
            id = room_id,
            name = payload.name,
            owner_id = owner_id
        ))

    room_service.room_repository.getAll.return_value = rooms

    result = await room_service.getAll()

    assert len(result) == COUNT

    for i in range(COUNT):
        assert result[i].name == f"name{i}"
        assert isinstance(result[i].id, UUID)