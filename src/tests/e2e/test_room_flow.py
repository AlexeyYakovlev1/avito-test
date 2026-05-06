import pytest
from fastapi import status

from entities.user_entity import UserRoleEnum
from tests.e2e.test_auth_flow import get_jwt_token

main_url = "/rooms"

async def create_room(client, token, room_data):
    headers = { "Authorization": f"Bearer {token}" }
    res_room_create = await client.post(f"{main_url}/create", json=room_data, headers=headers)

    return res_room_create

async def get_list_rooms(client, token):
    headers = { "Authorization": f"Bearer {token}" }
    res_room_list = await client.get(f"{main_url}/list", headers=headers)
    
    return res_room_list

# Успешный rooms/create
@pytest.mark.asyncio
async def test_rooms_create_admin(client):
    room_data = {
        "name": "name",
        "description": "description",
        "capacity": 10
    }
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Создаем комнату
    res_room_create = await create_room(client, token, room_data)
    
    assert res_room_create.status_code == status.HTTP_201_CREATED
    response_json = res_room_create.json()
    
    assert "room" in response_json
    room = response_json["room"]
    assert "id" in room
    assert room["name"] == room_data["name"]
    assert room["description"] == room_data["description"]
    assert room["capacity"] == room_data["capacity"]
    assert "createdAt" in room

# Без токена
@pytest.mark.asyncio
async def test_rooms_create_without_token(client):
    room_data = {
        "name": "name",
        "description": "description",
        "capacity": 10
    }
    # Создаем комнату
    res_room_create = await create_room(client, "", room_data)

    assert res_room_create.status_code == status.HTTP_401_UNAUTHORIZED
    assert res_room_create.json()["error"]["code"] == "UNAUTHORIZED"

# Невалидная роль
@pytest.mark.asyncio
async def test_rooms_create_invalid_role(client):
    room_data = {
        "name": "name",
        "description": "description",
        "capacity": 10
    }
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.USER)
    # Создаем комнату
    res_room_create = await create_room(client, token, room_data)

    assert res_room_create.status_code == status.HTTP_403_FORBIDDEN
    assert res_room_create.json()["error"]["code"] == "FORBIDDEN"

# Без name
@pytest.mark.asyncio
async def test_rooms_create_admin_without_name(client):
    room_data = {
        "name": "",
        "description": "description",
        "capacity": 10
    }
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Создаем комнату
    res_room_create = await create_room(client, token, room_data)

    assert res_room_create.status_code == status.HTTP_400_BAD_REQUEST
    assert res_room_create.json()["error"]["code"] == "INVALID_REQUEST"

# Только с name
@pytest.mark.asyncio
async def test_rooms_create_admin_only_name(client):
    room_data = { "name": "name" }
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Создаем комнату
    res_room_create = await create_room(client, token, room_data)

    assert res_room_create.status_code == status.HTTP_201_CREATED
    response_json = res_room_create.json()
    
    assert "room" in response_json
    room = response_json["room"]
    assert "id" in room
    assert room["name"] == room_data["name"]
    assert room["description"] is None
    assert room["capacity"] is None
    assert "createdAt" in room

# Получаем пустой список admin
@pytest.mark.asyncio
async def test_rooms_get_empty_list_admin(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Получаем список комнат
    res_room_list = await get_list_rooms(client, token)

    assert res_room_list.status_code == status.HTTP_200_OK
    response_json = res_room_list.json()

    assert "rooms" in response_json
    rooms = response_json["rooms"]
    assert len(rooms) == 0

# Получаем пустой список user
@pytest.mark.asyncio
async def test_rooms_get_empty_list_user(client):
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.USER)
    # Получаем список комнат
    res_room_list = await get_list_rooms(client, token)

    assert res_room_list.status_code == status.HTTP_200_OK
    response_json = res_room_list.json()

    assert "rooms" in response_json
    rooms = response_json["rooms"]
    assert len(rooms) == 0

# СОздаем комнату после чего получаем список комнат admin
@pytest.mark.asyncio
async def test_rooms_get_list_admin(client):
    room_data = {
        "name": "name",
        "description": "description",
        "capacity": 10
    }
    # Получаем токен
    token = await get_jwt_token(client, UserRoleEnum.ADMIN)
    # Создаем комнату
    await create_room(client, token, room_data)
    # Получаем список комнат
    res_room_list = await get_list_rooms(client, token)

    assert res_room_list.status_code == status.HTTP_200_OK
    response_json = res_room_list.json()

    assert "rooms" in response_json
    rooms = response_json["rooms"]
    assert len(rooms) == 1