import pytest
from fastapi import status
from jose import jwt

from config import settings
from entities.user_entity import UserRoleEnum

main_url = ""

async def get_jwt_token(client, role: UserRoleEnum):
    res_auth = await client.post(f"{main_url}/dummyLogin", json={ "role": role })
    return res_auth.json()["token"]

async def register(client, payload):
    res_register = await client.post(f"{main_url}/register", json=payload)
    return res_register

# Успешный dummyLogin с ролью admin
@pytest.mark.asyncio
async def test_dummy_login_admin(client):
    res = await client.post(f"{main_url}/dummyLogin", json={ "role": UserRoleEnum.ADMIN })

    assert res.status_code == status.HTTP_200_OK
    assert "token" in res.json()

# Успешный dummyLogin с ролью user
@pytest.mark.asyncio
async def test_dummy_login_user(client):
    res = await client.post(f"{main_url}/dummyLogin", json={ "role": UserRoleEnum.USER })

    assert res.status_code == status.HTTP_200_OK
    assert "token" in res.json()

# Невалидная роль
@pytest.mark.asyncio
async def test_dummy_login_invalid_role(client):
    res = await client.post(f"{main_url}/dummyLogin", json={ "role": "custom_role" })
    
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert res.json()["error"]["code"] == "INVALID_REQUEST"

# НИчего не передаем
@pytest.mark.asyncio
async def test_dummy_login_empty_body(client):
    res = await client.post(f"{main_url}/dummyLogin", json={})

    assert res.status_code == status.HTTP_400_BAD_REQUEST

# проверка на необходимые поля
@pytest.mark.asyncio
async def test_dummy_login_token_payload(client):
    token = await get_jwt_token(client, UserRoleEnum.USER)

    decoded = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])

    assert "user_id" in decoded
    assert "role" in decoded
    assert decoded["role"] == "user"

# проверка на один и тот же идентификатор пользователя
@pytest.mark.asyncio
async def test_dummy_login_same_id(client):
    token1 = await get_jwt_token(client, UserRoleEnum.USER)
    token2 = await get_jwt_token(client, UserRoleEnum.USER)

    decode1 = jwt.decode(token1, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    decode2 = jwt.decode(token2, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])

    assert decode1["user_id"] == decode2["user_id"]

# успешный /register
@pytest.mark.asyncio
async def test_register(client):
    payload = {
        "email": "user@example.com",
        "password": "secret123",
        "role": UserRoleEnum.ADMIN
    }
    res_register = await register(client, payload)

    assert res_register.status_code == status.HTTP_201_CREATED
    res_register_json = res_register.json()

    assert "user" in res_register_json
    assert "id" in res_register_json["user"]
    assert "email" in res_register_json["user"]
    assert "role" in res_register_json["user"]
    assert "createdAt" in res_register_json["user"]

# для /register пользователь уже существует
@pytest.mark.asyncio
async def test_register_user_exists(client):
    payload = {
        "email": "user@example.com",
        "password": "secret123",
        "role": UserRoleEnum.ADMIN
    }
    await register(client, payload)

    res_register_again = await register(client, payload)

    assert res_register_again.status_code == status.HTTP_400_BAD_REQUEST
    res_register_json = res_register_again.json()

    assert res_register_json["error"]["code"] == "INVALID_REQUEST"
    assert res_register_json["error"]["message"] == "user exists"

# для /register отдаем невалидные данные
@pytest.mark.asyncio
async def test_register_invalid_body(client):
    payload = {
        "email": "user@example",
        "password": "",
        "role": "custom_role"
    }
    res_register = await register(client, payload)

    assert res_register.status_code == status.HTTP_400_BAD_REQUEST
    res_register_json = res_register.json()

    assert res_register_json["error"]["code"] == "INVALID_REQUEST"
    assert res_register_json["error"]["message"] == "invalid request"

# успешный /login
@pytest.mark.asyncio
async def test_login(client):
    payload_register = {
        "email": "user@example.com",
        "password": "secret123",
        "role": UserRoleEnum.ADMIN
    }
    # регистрируем пользователя
    await register(client, payload_register)

    payload_login = {
        "email": "user@example.com",
        "password": "secret123"
    }

    # логинимся
    res_login = await client.post(f"{main_url}/login", json=payload_login)

    assert res_login.status_code == status.HTTP_200_OK
    res_login_json = res_login.json()

    assert "token" in res_login_json

# для /login пользователя не существует
@pytest.mark.asyncio
async def test_login_user_not_found(client):
    payload_login = {
        "email": "user@example.com",
        "password": "secret123"
    }

    # логинимся
    res_login = await client.post(f"{main_url}/login", json=payload_login)

    assert res_login.status_code == status.HTTP_401_UNAUTHORIZED
    res_login_json = res_login.json()
    
    assert res_login_json["error"]["code"] == "UNAUTHORIZED"
    assert res_login_json["error"]["message"] == "unauthorized"

# для /login передаем неправильный пароль
@pytest.mark.asyncio
async def test_login_password_invalid(client):
    payload_register = {
        "email": "user@example.com",
        "password": "secret123",
        "role": UserRoleEnum.ADMIN
    }
    # регистрируем пользователя
    await register(client, payload_register)

    payload_login = {
        "email": "user@example.com",
        "password": "secret12333"
    }

    # логинимся
    res_login = await client.post(f"{main_url}/login", json=payload_login)

    assert res_login.status_code == status.HTTP_401_UNAUTHORIZED
    assert res_login.json()["error"]["code"] == "UNAUTHORIZED"
    assert res_login.json()["error"]["message"] == "unauthorized"

# для /login передаем невалидные данные
@pytest.mark.asyncio
async def test_login_invalid_payload(client):
    payload_register = {
        "email": "user@example.com",
        "password": "secret123",
        "role": UserRoleEnum.ADMIN
    }
    # регистрируем пользователя
    await register(client, payload_register)

    payload_login = {
        "email": "user@example",
        "password": ""
    }

    # логинимся
    res_login = await client.post(f"{main_url}/login", json=payload_login)

    assert res_login.status_code == status.HTTP_400_BAD_REQUEST
    assert res_login.json()["error"]["code"] == "INVALID_REQUEST"
    assert res_login.json()["error"]["message"] == "invalid request"