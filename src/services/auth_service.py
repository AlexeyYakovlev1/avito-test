from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import status
from jose import jwt

from config import settings
from dto.dummy_login_dto import DummyLoginRequest
from dto.login_dto import LoginRequest
from dto.register_dto import RegisterRequest
from entities import User
from exception import AppException
from lib.logger_lib import logger
from repositories.user_repository import UserRepository


class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def login(self, payload: LoginRequest) -> str:
        # Проверка существования пользователя по email
        usr_data = await self.user_repository.getUserByEmail(payload.email)
        if usr_data is None:
            raise AppException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                code="UNAUTHORIZED", 
                message="unauthorized"
            )

        # проверка пароля
        verify_password = bcrypt.checkpw(payload.password.encode("utf-8"), usr_data.password.encode("utf-8"))
        if verify_password is False:
            raise AppException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                code="UNAUTHORIZED", 
                message="unauthorized"
            )

        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        payload_jwt = { "user_id": str(usr_data.id), "role": usr_data.role, "exp": expire }
        token = jwt.encode(payload_jwt, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
        
        return token

    async def register(self, payload: RegisterRequest) -> User:
        # проверка существования юзера с таким email
        user_exists = await self.user_repository.userExistsByEmail(payload.email)
        if user_exists:
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                code="INVALID_REQUEST", 
                message="user exists"
            )
        
        # хешируем пароль
        hashed_password = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt())
        hashed_password_str = hashed_password.decode("utf-8")

        new_user = await self.user_repository.createOneFromRegister(payload.email, hashed_password_str, payload.role)

        return new_user
        
    async def dummyLogin(self, payload: DummyLoginRequest) -> str:        
        user_id = None
        
        # Проверяем существует ли пользователь с такой ролью
        user_exists_by_current_role = await self.user_repository.userExistsByRole(payload.role)
        if user_exists_by_current_role is False:
            # Создаем пользователя
            new_user = await self.user_repository.createOne(payload)
            user_id = new_user.id
        else:
            # Забираем идентификатоh найденного пользователя
            user_id = await self.user_repository.getIdByRole(payload.role)

        if user_id is None:
            logger.error("USER_ID IS NONE: Пользователь не найден и не был создан!")
            return None

        # Настраиваем jwt
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        payload_jwt = { "user_id": str(user_id), "role": payload.role, "exp": expire }
        token = jwt.encode(payload_jwt, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

        return token