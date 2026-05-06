from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from dto.dummy_login_dto import DummyLoginRequest, TokenResponse
from dto.login_dto import LoginRequest
from dto.register_dto import RegisterRequest, RegisterResponse
from entities.user_entity import UserRoleEnum
from exception import AppException
from lib.db_lib import get_db
from repositories.user_repository import UserRepository
from services.auth_service import AuthService

router = APIRouter(tags=["auth"])

def get_user_repository(session: AsyncSession = Depends(get_db)) -> UserRepository:
    return UserRepository(session)

def get_auth_service(user_repository: UserRepository = Depends(get_user_repository)) -> AuthService:
    return AuthService(user_repository)

@router.post("/dummyLogin", response_model=TokenResponse)
async def dummyLogin(
    loginData: DummyLoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    # проверка на валидность приходящей роли
    valid_values = { item.value for item in UserRoleEnum }
    if loginData.role not in valid_values:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            code="INVALID_REQUEST", 
            message="invalid role, must be 'admin' or 'user'"
        )

    token = await auth_service.dummyLogin(loginData)
    if token is None:
        raise AppException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            code="INTERNAL_ERROR", 
            message="internal server error"
        )

    return TokenResponse(token=token)

@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    new_user = await auth_service.register(payload)
    return RegisterResponse(user=new_user)

@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    token = await auth_service.login(payload)
    return TokenResponse(token=token)