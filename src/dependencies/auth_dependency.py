from fastapi import Depends, Request, status
from jose import jwt

from config import settings
from exception import AppException


async def get_usr(request: Request):
    # проверка на наличие заголовка
    header = request.headers.get("Authorization")
    if header is None:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED", 
            message="unauthorized"
        )

    try:
        # проверка токена
        token = header.split()[1]
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return { "user_id": payload["user_id"], "role": payload["role"] }
    except Exception:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED", 
            message="unauthorized"
        )

def check_required_role(required_role: str):
    async def role_checker(usr = Depends(get_usr)):
        if usr["role"] != required_role:
            raise AppException(
                status_code=status.HTTP_403_FORBIDDEN,
                code="FORBIDDEN", 
                message="forbidden"
            )
        return usr
    
    return role_checker