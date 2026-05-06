from pydantic import BaseModel

from entities.user_entity import UserRoleEnum


class DummyLoginRequest(BaseModel):
    role: UserRoleEnum

class TokenResponse(BaseModel):
    token: str