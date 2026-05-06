from datetime import datetime, timedelta, timezone
from uuid import uuid4 as generate_uuid

import pytest
from fastapi import status
from jose import jwt as jose_jwt

from config import settings
from entities.booking_entity import BookingStatus
from entities.user_entity import UserRoleEnum
from tests.e2e.conftest import create_past_booking, create_past_slot
from tests.e2e.test_auth_flow import get_jwt_token
from tests.e2e.test_room_flow import create_room
from tests.e2e.test_schedule_flow import create_schedule
from tests.e2e.test_slot_flow import get_slots

main_url = "/bookings"

async def create_booking(client, slot_id, token):
    res_booking_create = await client.post(
        f"{main_url}/create", 
        json={ "slotId": slot_id },
        headers={ "Authorization": f"Bearer {token}" }
    )
    return res_booking_create

async def get_bookings_with_pagination(client, pagination, token):
    page = pagination["page"]
    pageSize = pagination["pageSize"]

    res_bookings_get = await client.get(
        f"{main_url}/list?page={page}&pageSize={pageSize}", 
        headers={ "Authorization": f"Bearer {token}" }
    )

    return res_bookings_get

async def get_bookings_for_user(client, token):
    res_bookings_for_user = await client.get(f"{main_url}/my", headers={ "Authorization": f"Bearer {token}" })
    return res_bookings_for_user

async def cancel_booking(client, booking_id, token):
    res_booking_cancel = await client.post(f"{main_url}/{booking_id}/cancel", headers={ "Authorization": f"Bearer {token}" })
    return res_booking_cancel

# Успешный /bookings/create user
@pytest.mark.asyncio
async def test_create_booking_user(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    res_booking_create = await create_booking(client, target_slot["id"], token_user)

    assert res_booking_create.status_code == status.HTTP_201_CREATED
    res_booking_create_json = res_booking_create.json()
    assert "booking" in res_booking_create_json
    
    assert "id" in res_booking_create_json["booking"]
    assert "slotId" in res_booking_create_json["booking"]
    assert "userId" in res_booking_create_json["booking"]
    assert "status" in res_booking_create_json["booking"]
    assert "conferenceLink" in res_booking_create_json["booking"]
    assert "createdAt" in res_booking_create_json["booking"]

# без токена
@pytest.mark.asyncio
async def test_create_booking_without_token(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    res_booking_create = await create_booking(client, target_slot["id"], "")

    assert res_booking_create.status_code == status.HTTP_401_UNAUTHORIZED
    assert res_booking_create.json()["error"]["code"] == "UNAUTHORIZED"
    assert res_booking_create.json()["error"]["message"] == "unauthorized"

# с ролью admin
@pytest.mark.asyncio
async def test_create_booking_admin(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    res_booking_create = await create_booking(client, target_slot["id"], token_admin)

    assert res_booking_create.status_code == status.HTTP_403_FORBIDDEN
    assert res_booking_create.json()["error"]["code"] == "FORBIDDEN"
    assert res_booking_create.json()["error"]["message"] == "forbidden"

# слота не существует
@pytest.mark.asyncio
async def test_create_booking_slot_not_found(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [2],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Создаем бронь на слот
    res_booking_create = await create_booking(client, str(generate_uuid()), token_user)

    assert res_booking_create.status_code == status.HTTP_404_NOT_FOUND
    assert res_booking_create.json()["error"]["code"] == "SLOT_NOT_FOUND"
    assert res_booking_create.json()["error"]["message"] == "slot not found"

# слот не актуален по времени
@pytest.mark.asyncio
async def test_create_booking_past_slot(client, db_session_factory):
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаём комнату и расписание
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    schedule_data = { "daysOfWeek": [2], "startTime": "06:00", "endTime": "23:30" }
    res_schedule = await create_schedule(client, room_id, schedule_data, token_admin)
    schedule_id = res_schedule.json()["schedule"]["id"]

    # Создаём слот в прошлом напрямую в БД
    past_slot_id = await create_past_slot(db_session_factory, schedule_id)

    # Пытаемся забронировать устаревший слот
    res = await client.post(
        f"{main_url}/create",
        json={ "slotId": past_slot_id },
        headers={ "Authorization": f"Bearer {token_user}" }
    )

    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert res.json()["error"]["code"] == "INVALID_REQUEST"

# слот уже занят (забронирован другим юзеромв)
@pytest.mark.asyncio
async def test_create_booking_slot_occupied(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user1 = await get_jwt_token(client, UserRoleEnum.USER)
    token_user2 = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user1, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user1)

    # Создаем бронь на тот же слот только для другого юзера
    res_booking_create = await create_booking(client, target_slot["id"], token_user2)

    assert res_booking_create.status_code == status.HTTP_409_CONFLICT
    res_booking_create_json = res_booking_create.json()
    assert res_booking_create_json["error"]["code"] == "SLOT_ALREADY_BOOKED"
    assert res_booking_create_json["error"]["message"] == "slot occupied"

# Успешный /bookings/list
@pytest.mark.asyncio
async def test_get_bookings_admin(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слоты
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot1 = res_slots_get.json()["slots"][-1]
    target_slot2 = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слоты
    await create_booking(client, target_slot1["id"], token_user)
    await create_booking(client, target_slot2["id"], token_user)

    # Получаем списком брони
    res_bookings_get = await get_bookings_with_pagination(client, { "page": 1, "pageSize": 1 }, token_admin)

    assert res_bookings_get.status_code == status.HTTP_200_OK
    res_bookings_get_json = res_bookings_get.json()
    
    assert "bookings" in res_bookings_get_json
    assert "pagination" in res_bookings_get_json

    assert len(res_bookings_get_json["bookings"]) == 1
    assert "id" in res_bookings_get_json["bookings"][0]
    assert "slotId" in res_bookings_get_json["bookings"][0]
    assert "userId" in res_bookings_get_json["bookings"][0]
    assert "status" in res_bookings_get_json["bookings"][0]
    assert "conferenceLink" in res_bookings_get_json["bookings"][0]
    assert "createdAt" in res_bookings_get_json["bookings"][0]

    assert "page" in res_bookings_get_json["pagination"]
    assert "pageSize" in res_bookings_get_json["pagination"]
    assert "total" in res_bookings_get_json["pagination"]

    assert res_bookings_get_json["pagination"]["total"] == 2

# пытаемся получить брони без токена
@pytest.mark.asyncio
async def test_get_bookings_without_token(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слоты
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot1 = res_slots_get.json()["slots"][-1]
    target_slot2 = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слоты
    await create_booking(client, target_slot1["id"], token_user)
    await create_booking(client, target_slot2["id"], token_user)

    # Получаем списком брони
    res_bookings_get = await get_bookings_with_pagination(client, { "page": 1, "pageSize": 1 }, "")

    assert res_bookings_get.status_code == status.HTTP_401_UNAUTHORIZED
    res_bookings_get_json = res_bookings_get.json()
    
    assert res_bookings_get_json["error"]["code"] == "UNAUTHORIZED"
    assert res_bookings_get_json["error"]["message"] == "unauthorized"

# пытаемся получить брони через user
@pytest.mark.asyncio
async def test_get_bookings_user(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слоты
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot1 = res_slots_get.json()["slots"][-1]
    target_slot2 = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слоты
    await create_booking(client, target_slot1["id"], token_user)
    await create_booking(client, target_slot2["id"], token_user)

    # Получаем списком брони
    res_bookings_get = await get_bookings_with_pagination(client, { "page": 1, "pageSize": 1 }, token_user)

    assert res_bookings_get.status_code == status.HTTP_403_FORBIDDEN
    res_bookings_get_json = res_bookings_get.json()
    
    assert res_bookings_get_json["error"]["code"] == "FORBIDDEN"
    assert res_bookings_get_json["error"]["message"] == "forbidden"

# невалидные query параметры для пагинации
@pytest.mark.asyncio
async def test_get_bookings_invalid_pagination(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слоты
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot1 = res_slots_get.json()["slots"][-1]
    target_slot2 = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слоты
    await create_booking(client, target_slot1["id"], token_user)
    await create_booking(client, target_slot2["id"], token_user)

    # Получаем списком брони
    res_bookings_get = await get_bookings_with_pagination(client, { "page": 0, "pageSize": 122 }, token_admin)

    assert res_bookings_get.status_code == status.HTTP_400_BAD_REQUEST
    res_bookings_get_json = res_bookings_get.json()
    
    assert res_bookings_get_json["error"]["code"] == "INVALID_REQUEST"
    assert res_bookings_get_json["error"]["message"] == "page must be at least 1 and pageSize must not exceed 100"

# Успешный /bookings/my
@pytest.mark.asyncio
async def test_get_bookings_for_user(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, token_user)

    assert res_bookings_for_user.status_code == status.HTTP_200_OK
    res_bookings_for_user_json = res_bookings_for_user.json()

    assert "bookings" in res_bookings_for_user_json
    assert len(res_bookings_for_user_json["bookings"]) == 1
    assert "id" in res_bookings_for_user_json["bookings"][0]
    assert "slotId" in res_bookings_for_user_json["bookings"][0]
    assert "userId" in res_bookings_for_user_json["bookings"][0]
    assert "status" in res_bookings_for_user_json["bookings"][0]
    assert "conferenceLink" in res_bookings_for_user_json["bookings"][0]
    assert "createdAt" in res_bookings_for_user_json["bookings"][0]

# для /bookings/my не передаем токен
@pytest.mark.asyncio
async def test_get_bookings_for_user_without_token(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, "")

    assert res_bookings_for_user.status_code == status.HTTP_401_UNAUTHORIZED
    res_bookings_for_user_json = res_bookings_for_user.json()

    assert res_bookings_for_user_json["error"]["code"] == "UNAUTHORIZED"
    assert res_bookings_for_user_json["error"]["message"] == "unauthorized"

# для /bookings/my передаем роль admin
@pytest.mark.asyncio
async def test_get_bookings_for_user_with_admin(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, token_admin)

    assert res_bookings_for_user.status_code == status.HTTP_403_FORBIDDEN
    res_bookings_for_user_json = res_bookings_for_user.json()

    assert res_bookings_for_user_json["error"]["code"] == "FORBIDDEN"
    assert res_bookings_for_user_json["error"]["message"] == "forbidden"

# для /bookings/my получаем только брони на будущие слоты
@pytest.mark.asyncio
async def test_get_futures_bookings_for_user(client, db_session_factory):
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    schedule_data = { "daysOfWeek": [datetime.now().isoweekday()], "startTime": "06:00", "endTime": "23:30" }
    res_schedule_create = await create_schedule(client, room_id, schedule_data, token_admin)
    schedule_id = res_schedule_create.json()["schedule"]["id"]

    # Будущий слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Прошлый слот напрямую в БД
    past_slot_id = await create_past_slot(db_session_factory, schedule_id)

    # Достаём user_id из токена
    decoded = jose_jwt.get_unverified_claims(token_user)
    user_id = decoded["user_id"]

    # Бронируем будущий слот через API
    await create_booking(client, target_slot["id"], token_user)
    # Бронируем прошлый слот напрямую в БД
    await create_past_booking(db_session_factory, past_slot_id, user_id)

    # Проверяем что вернулась только 1 бронь (будущая)
    res_bookings_for_user = await get_bookings_for_user(client, token_user)
    assert res_bookings_for_user.status_code == status.HTTP_200_OK
    res_json = res_bookings_for_user.json()
    assert len(res_json["bookings"]) == 1
    assert res_json["bookings"][0]["slotId"] == target_slot["id"]

# Успешный /bookings/cancel
@pytest.mark.asyncio
async def test_cancel_booking(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, token_user)
    booking_id = res_bookings_for_user.json()["bookings"][0]["id"]

    # Отменяем бронь
    res_booking_cancel = await cancel_booking(client, booking_id, token_user)
    
    assert res_booking_cancel.status_code == status.HTTP_200_OK
    res_booking_cancel_json = res_booking_cancel.json()

    assert "booking" in res_booking_cancel_json
    assert "id" in res_booking_cancel_json["booking"]
    assert "slotId" in res_booking_cancel_json["booking"]
    assert "userId" in res_booking_cancel_json["booking"]
    assert "status" in res_booking_cancel_json["booking"]
    assert "conferenceLink" in res_booking_cancel_json["booking"]
    assert "createdAt" in res_booking_cancel_json["booking"]

    assert res_booking_cancel_json["booking"]["status"] == BookingStatus.CANCELLED

# /bookings/cancel без токена 
@pytest.mark.asyncio
async def test_cancel_booking_without_token(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, token_user)
    booking_id = res_bookings_for_user.json()["bookings"][0]["id"]

    # Отменяем бронь
    res_booking_cancel = await cancel_booking(client, booking_id, "")
    
    assert res_booking_cancel.status_code == status.HTTP_401_UNAUTHORIZED
    res_booking_cancel_json = res_booking_cancel.json()

    assert res_booking_cancel_json["error"]["code"] == "UNAUTHORIZED"
    assert res_booking_cancel_json["error"]["message"] == "unauthorized"

# /bookings/cancel через admin
@pytest.mark.asyncio
async def test_cancel_booking_admin(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, token_user)
    booking_id = res_bookings_for_user.json()["bookings"][0]["id"]

    # Отменяем бронь
    res_booking_cancel = await cancel_booking(client, booking_id, token_admin)
    
    assert res_booking_cancel.status_code == status.HTTP_403_FORBIDDEN
    res_booking_cancel_json = res_booking_cancel.json()

    assert res_booking_cancel_json["error"]["code"] == "FORBIDDEN"
    assert res_booking_cancel_json["error"]["message"] == "forbidden"

# /bookings/cancel брони не существует
@pytest.mark.asyncio
async def test_cancel_booking_not_found(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [2],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Отменяем бронь
    res_booking_cancel = await cancel_booking(client, generate_uuid(), token_user)
    
    assert res_booking_cancel.status_code == status.HTTP_404_NOT_FOUND
    res_booking_cancel_json = res_booking_cancel.json()

    assert res_booking_cancel_json["error"]["code"] == "BOOKING_NOT_FOUND"
    assert res_booking_cancel_json["error"]["message"] == "booking not found"

# /bookings/cancel владелец брони другой
@pytest.mark.asyncio
async def test_cancel_booking_owner_other(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)
    
    # Настраиваем токен для левого пользователя
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = { "user_id": str(generate_uuid()), "role": UserRoleEnum.USER, "exp": expire }
    token_user_other = jose_jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, token_user)
    booking_id = res_bookings_for_user.json()["bookings"][0]["id"]

    # Отменяем бронь
    res_booking_cancel = await cancel_booking(client, booking_id, token_user_other)
    
    assert res_booking_cancel.status_code == status.HTTP_403_FORBIDDEN
    res_booking_cancel_json = res_booking_cancel.json()

    assert res_booking_cancel_json["error"]["code"] == "FORBIDDEN"
    assert res_booking_cancel_json["error"]["message"] == "forbidden"

# Успешный /bookings/cancel - отмена уже отмененной брони
@pytest.mark.asyncio
async def test_cancel_canceled_booking(client):
    # Получаем токен admin
    token_admin = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем токен user
    token_user = await get_jwt_token(client, UserRoleEnum.USER)

    # Создаем комнату
    res_room_create = await create_room(client, token_admin, { "name": "name" })
    room_id = res_room_create.json()["room"]["id"]

    # Создаем расписание
    schedule_data = {
        "daysOfWeek": [datetime.now().isoweekday()],
        "startTime": "06:00",
        "endTime": "23:30"
    }
    await create_schedule(client, room_id, schedule_data, token_admin)

    # Выбираем слот
    res_slots_get = await get_slots(client, room_id, token_user, datetime.now().strftime("%Y-%m-%d"))
    target_slot = res_slots_get.json()["slots"][-2]

    # Создаем бронь на слот
    await create_booking(client, target_slot["id"], token_user)

    # Забираем брони для текущего пользователя
    res_bookings_for_user = await get_bookings_for_user(client, token_user)
    booking_id = res_bookings_for_user.json()["bookings"][0]["id"]

    # Отменяем бронь
    await cancel_booking(client, booking_id, token_user)

    # Отменяем туже бронь еще раз
    res_booking_cancel = await cancel_booking(client, booking_id, token_user)
    
    assert res_booking_cancel.status_code == status.HTTP_200_OK
    res_booking_cancel_json = res_booking_cancel.json()

    assert "booking" in res_booking_cancel_json
    assert "id" in res_booking_cancel_json["booking"]
    assert "slotId" in res_booking_cancel_json["booking"]
    assert "userId" in res_booking_cancel_json["booking"]
    assert "status" in res_booking_cancel_json["booking"]
    assert "conferenceLink" in res_booking_cancel_json["booking"]
    assert "createdAt" in res_booking_cancel_json["booking"]

    assert res_booking_cancel_json["booking"]["status"] == BookingStatus.CANCELLED