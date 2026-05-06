from pydantic import BaseModel, EmailStr, Field

from dto.user_dto import UserOut
from entities.user_entity import UserRoleEnum


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    role: UserRoleEnum

class RegisterResponse(BaseModel):
    user: UserOut