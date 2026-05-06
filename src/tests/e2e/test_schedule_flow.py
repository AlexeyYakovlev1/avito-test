from uuid import uuid4 as generate_uuid

import pytest
from fastapi import status

from entities.user_entity import UserRoleEnum
from tests.e2e.test_auth_flow import get_jwt_token
from tests.e2e.test_room_flow import create_room

main_url = "/rooms"

async def create_schedule(client, room_id, schedule_data, token):
    headers = { "Authorization": f"Bearer {token}" }
    res_schedule_create = await client.post(
        f"{main_url}/{room_id}/schedule/create",
        json=schedule_data,
        headers=headers
    )

    return res_schedule_create

# Успешный rooms/{roomId}/schedule/create admin
@pytest.mark.asyncio
async def test_schedule_create_admin(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    room_data = { "name": "name" }
    # Создаем комнату
    res_room_create = await create_room(client, token, room_data)
    room_id = res_room_create.json()["room"]["id"]

    schedule_data = {
        "daysOfWeek": [1,2,3],
        "startTime": "10:00",
        "endTime": "13:00"
    }

    # Создаем расписание
    res_schedule_create = await create_schedule(client, room_id, schedule_data, token)

    assert "schedule" in res_schedule_create.json()
    schedule = res_schedule_create.json()["schedule"]
    assert "id" in schedule
    assert schedule["roomId"] == room_id

    # сравниваем только часы и минуты (из за ошибок 10:00 != 10:00:00)
    assert schedule["startTime"][:5] == schedule_data["startTime"]
    assert schedule["endTime"][:5] == schedule_data["endTime"]

# без токена
@pytest.mark.asyncio
async def test_schedule_create_without_token(client):
    room_id = generate_uuid()

    schedule_data = {
        "daysOfWeek": [1,2,3],
        "startTime": "10:00",
        "endTime": "13:00"
    }

    # Создаем расписание
    res_schedule_create = await create_schedule(client, room_id, schedule_data, "")

    assert res_schedule_create.status_code == status.HTTP_401_UNAUTHORIZED
    assert res_schedule_create.json()["error"]["code"] == "UNAUTHORIZED"
    assert res_schedule_create.json()["error"]["message"] == "unauthorized"

# через невалидную роль
@pytest.mark.asyncio
async def test_schedule_create_user(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.USER)
    room_id = generate_uuid()

    schedule_data = {
        "daysOfWeek": [1,2,3],
        "startTime": "10:00",
        "endTime": "13:00"
    }

    # Создаем расписание
    res_schedule_create = await create_schedule(client, room_id, schedule_data, token)

    assert res_schedule_create.status_code == status.HTTP_403_FORBIDDEN
    assert res_schedule_create.json()["error"]["code"] == "FORBIDDEN"
    assert res_schedule_create.json()["error"]["message"] == "forbidden"

# комната не существует
@pytest.mark.asyncio
async def test_schedule_create_room_not_found(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    room_id = generate_uuid()

    schedule_data = {
        "daysOfWeek": [1,2,3],
        "startTime": "10:00",
        "endTime": "13:00"
    }

    # Создаем расписание
    res_schedule_create = await create_schedule(client, room_id, schedule_data, token)

    assert res_schedule_create.status_code == status.HTTP_404_NOT_FOUND
    assert res_schedule_create.json()["error"]["code"] == "ROOM_NOT_FOUND"
    assert res_schedule_create.json()["error"]["message"] == "room not found"

# расписание уже существует
@pytest.mark.asyncio
async def test_schedule_create_exists(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)

    room_data = { "name": "name" }

    # Создаем комнату
    res_room_create = await create_room(client, token, room_data)
    room_id = res_room_create.json()["room"]["id"]

    schedule_data = {
        "daysOfWeek": [1,2,3],
        "startTime": "10:00",
        "endTime": "13:00"
    }

    # Создаем расписание 1
    await create_schedule(client, room_id, schedule_data, token)

    # Создаем расписание 2
    res_schedule_create_again = await create_schedule(client, room_id, schedule_data, token)

    assert res_schedule_create_again.status_code == status.HTTP_409_CONFLICT
    assert res_schedule_create_again.json()["error"]["code"] == "SCHEDULE_EXISTS"
    assert res_schedule_create_again.json()["error"]["message"] == "schedule exists"