from unittest.mock import AsyncMock
from uuid import uuid4 as generate_uuid

import bcrypt
import pytest
from fastapi import status
from jose import jwt

from config import settings
from dto.dummy_login_dto import DummyLoginRequest
from dto.login_dto import LoginRequest
from dto.register_dto import RegisterRequest
from entities.user_entity import User, UserRoleEnum
from exception import AppException
from services.auth_service import AuthService


@pytest.fixture
def auth_service():
    user_repository = AsyncMock()
    return AuthService(user_repository)

# Пользователь с приходящей валидной ролью существует (берем id и отдаем jwt токен)
@pytest.mark.asyncio
async def test_dummy_login_user_exists(auth_service):
    auth_service.user_repository.userExistsByRole.return_value = True
    auth_service.user_repository.getIdByRole.return_value = generate_uuid()

    payload = DummyLoginRequest(role=UserRoleEnum.USER)
    token = await auth_service.dummyLogin(payload)

    assert token is not None
    assert isinstance(token, str)

    auth_service.user_repository.createOne.assert_not_called() # не должен вызываться если юзер есть

# Пользователя с приходящей ролью не существует (создаем пользователя и возвращаем jwt токен)
@pytest.mark.asyncio
async def test_dummy_login_user_not_exists(auth_service):
    new_user = User(role=UserRoleEnum.ADMIN)
    new_user.id = generate_uuid()
    
    auth_service.user_repository.userExistsByRole.return_value = False
    auth_service.user_repository.createOne.return_value = new_user

    payload = DummyLoginRequest(role=UserRoleEnum.ADMIN)
    token = await auth_service.dummyLogin(payload)

    assert token is not None
    assert isinstance(token, str)

    auth_service.user_repository.getIdByRole.assert_not_called() # не должен вызываться если юзера нет

# проверка на валидные поля токена
@pytest.mark.asyncio
async def test_dummy_login_valid_properties(auth_service):
    user_role = UserRoleEnum.ADMIN
    user_id = generate_uuid()

    current_user = User(role=user_role)
    current_user.id = user_id

    auth_service.user_repository.userExistsByRole.return_value = True
    auth_service.user_repository.getIdByRole.return_value = user_id

    payload = DummyLoginRequest(role=user_role)
    token = await auth_service.dummyLogin(payload)

    decoded = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    assert str(decoded["user_id"]) == str(user_id)
    assert decoded["role"] == user_role

    auth_service.user_repository.createOne.assert_not_called()

# получаем token None
@pytest.mark.asyncio
async def test_dummy_login_token_is_none(auth_service):
    auth_service.user_repository.userExistsByRole.return_value = True
    auth_service.user_repository.getIdByRole.return_value = None

    payload = DummyLoginRequest(role=UserRoleEnum.ADMIN)
    token = await auth_service.dummyLogin(payload)

    assert token is None
    assert not isinstance(token, str)

# успешная регистрация
@pytest.mark.asyncio
async def test_register(auth_service):
    payload = RegisterRequest(
        email="user@example.com",
        password="secret123",
        role=UserRoleEnum.ADMIN
    )
    
    hashed_password = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt())

    exists_user = User(
        id = generate_uuid(),
        role=payload.role,
        email=payload.email,
        password=hashed_password
    )
    
    auth_service.user_repository.userExistsByEmail.return_value = False
    auth_service.user_repository.createOneFromRegister.return_value = exists_user

    result_user = await auth_service.register(payload)

    assert result_user.id is not None
    assert result_user.email is not None
    assert result_user.role is not None

# при регистрации пользователь с таким email суещствует
@pytest.mark.asyncio
async def test_register_user_exists(auth_service):
    payload = RegisterRequest(
        email="user@example.com",
        password="secret123",
        role=UserRoleEnum.ADMIN
    )

    auth_service.user_repository.userExistsByEmail.return_value = True

    with pytest.raises(AppException) as exc:
        await auth_service.register(payload)

    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
    assert exc.value.code == "INVALID_REQUEST"
    assert exc.value.message == "user exists"

    auth_service.user_repository.createOneFromRegister.assert_not_called()

# успешный login
@pytest.mark.asyncio
async def test_login(auth_service):
    payload = LoginRequest(
        email="user@example.com",
        password="secret123"
    )

    hashed_password = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt())

    usr = User(
        id = generate_uuid(),
        role=UserRoleEnum.ADMIN,
        email=payload.email,
        password=hashed_password.decode("utf-8")
    )
    
    auth_service.user_repository.userExistsByEmail.return_value = True
    auth_service.user_repository.getUserByEmail.return_value = usr

    result = await auth_service.login(payload)

    assert isinstance(result, str)

# для login пользователя не существует
@pytest.mark.asyncio
async def test_login_user_not_found(auth_service):
    payload = LoginRequest(email="user@example.com", password="secret123")
    auth_service.user_repository.getUserByEmail.return_value = None

    with pytest.raises(AppException) as exc:
        await auth_service.login(payload)
    
    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.code == "UNAUTHORIZED"
    assert exc.value.message == "unauthorized"

# для login передаем неправильный пароль
@pytest.mark.asyncio
async def test_login_password_invalid(auth_service):
    payload = LoginRequest(
        email="user@example.com",
        password="secret123"
    )

    hashed_password = bcrypt.hashpw("other_secret123".encode("utf-8"), bcrypt.gensalt())

    usr = User(
        id = generate_uuid(),
        role=UserRoleEnum.ADMIN,
        email=payload.email,
        password=hashed_password.decode("utf-8")
    )
    
    auth_service.user_repository.userExistsByEmail.return_value = True
    auth_service.user_repository.getUserByEmail.return_value = usr

    with pytest.raises(AppException) as exc:
        await auth_service.login(payload)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.code == "UNAUTHORIZED"
    assert exc.value.message == "unauthorized"