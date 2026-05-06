from datetime import datetime
from uuid import uuid4 as generate_uuid

import pytest
from fastapi import status

from entities.user_entity import UserRoleEnum
from tests.e2e.test_auth_flow import get_jwt_token
from tests.e2e.test_room_flow import create_room
from tests.e2e.test_schedule_flow import create_schedule

main_url = "/rooms"

async def get_slots(client, room_id, token, query_date):
    headers = { "Authorization": f"Bearer {token}" }
    res_slots_get = await client.get(f"{main_url}/{room_id}/slots/list?date={query_date}", headers=headers)
    return res_slots_get

# Успешный /rooms/{roomId}/slots/list (admin)
@pytest.mark.asyncio
async def test_get_slots_admin(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)

    # Создаем комнату
    res_room_create = await create_room(client, token, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    current_day = datetime.now().isoweekday()

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [current_day, current_day + 1, current_day + 2],
        "startTime": "10:00",
        "endTime": "13:00"
    }
    await create_schedule(client, room_id, schedule_data, token)

    # для трех дней (пн, вт, ср) слоты (по 6 на каждый день):
    # 10:00-10:30
    # 10:30-11:00
    # 11:00-11:30
    # 11:30-12:00
    # 12:00-12:30
    # 12:30-13:00

    # получаем слоты для текущей комнаты по созданному расписанию
    res_slots_get = await get_slots(client, room_id, token, datetime.now().strftime("%Y-%m-%d"))
    assert res_slots_get.status_code == status.HTTP_200_OK
    slots_get = res_slots_get.json()

    assert "slots" in slots_get
    assert len(slots_get["slots"]) == 6
    assert "id" in slots_get["slots"][0]
    assert "roomId" in slots_get["slots"][0]
    assert "start" in slots_get["slots"][0]
    assert "end" in slots_get["slots"][0]

# Успешный /rooms/{roomId}/slots/list (user)
@pytest.mark.asyncio
async def test_get_slots_user(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    current_day = datetime.now().isoweekday()

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [current_day, current_day + 1, current_day + 2],
        "startTime": "10:00",
        "endTime": "13:00"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # получаем слоты для текущей комнаты по созданному расписанию
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))

    assert res_slots_get.status_code == status.HTTP_200_OK
    slots_get = res_slots_get.json()

    assert "slots" in slots_get
    assert len(slots_get["slots"]) == 6
    assert "id" in slots_get["slots"][0]
    assert "roomId" in slots_get["slots"][0]
    assert "start" in slots_get["slots"][0]
    assert "end" in slots_get["slots"][0]

# без токена
@pytest.mark.asyncio
async def test_get_slots_without_token(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    current_day = datetime.now().isoweekday()

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [current_day, current_day + 1, current_day + 2],
        "startTime": "10:00",
        "endTime": "13:00"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # получаем слоты для текущей комнаты по созданному расписанию
    res_slots_get = await get_slots(client, room_id, "", datetime.now().strftime("%Y-%m-%d"))

    assert res_slots_get.status_code == status.HTTP_401_UNAUTHORIZED
    res_slots_get.json()["error"]["code"] == "UNAUTHORIZED"
    res_slots_get.json()["error"]["message"] == "unauthorized"

# без query date
@pytest.mark.asyncio
async def test_get_slots_without_date(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    headers = { "Authorization": f"Bearer {token}" }

    # Создаем комнату
    res_room_create = await create_room(client, token, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [1,2,3],
        "startTime": "10:00",
        "endTime": "13:00"
    }
    await create_schedule(client, room_id, schedule_data, token)

    res_slots_get = await client.get(f"{main_url}/{room_id}/slots/list", headers=headers)

    assert res_slots_get.status_code == status.HTTP_400_BAD_REQUEST
    res_slots_get.json()["error"]["code"] == "INVALID_REQUEST"

# невалидный query date
@pytest.mark.asyncio
async def test_get_slots_invalid_date(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)

    # Создаем комнату
    res_room_create = await create_room(client, token, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [1,2,3],
        "startTime": "10:00",
        "endTime": "13:00"
    }
    await create_schedule(client, room_id, schedule_data, token)

    res_slots_get = await get_slots(client, room_id, token, "29-299-01")

    assert res_slots_get.status_code == status.HTTP_400_BAD_REQUEST
    res_slots_get.json()["error"]["code"] == "INVALID_REQUEST"

# комнаты не существует
@pytest.mark.asyncio
async def test_get_slots_room_not_found(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)

    # Создаем комнату
    res_room_create = await create_room(client, token, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    current_day = datetime.now().isoweekday()

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [current_day, current_day + 1, current_day + 2],
        "startTime": "10:00",
        "endTime": "13:00"
    }
    await create_schedule(client, room_id, schedule_data, token)

    res_slots_get = await get_slots(client, generate_uuid(), token, datetime.now().strftime("%Y-%m-%d"))

    assert res_slots_get.status_code == status.HTTP_404_NOT_FOUND
    res_slots_get.json()["error"]["code"] == "ROOM_NOT_FOUND"
    res_slots_get.json()["error"]["message"] == "room not found"

# расписания не существует
@pytest.mark.asyncio
async def test_get_slots_schedule_not_found(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)

    # Создаем комнату
    res_room_create = await create_room(client, token, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    res_slots_get = await get_slots(client, room_id, token, datetime.now().strftime("%Y-%m-%d"))

    assert res_slots_get.status_code == status.HTTP_200_OK

    assert "slots" in res_slots_get.json()
    assert len(res_slots_get.json()["slots"]) == 0