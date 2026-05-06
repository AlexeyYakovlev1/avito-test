from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from entities.user_entity import UserRoleEnum


class UserOut(BaseModel):
    id: UUID
    email: str
    role: UserRoleEnum
    created_at: datetime = Field(serialization_alias="createdAt")

    model_config = { "from_attributes": True }