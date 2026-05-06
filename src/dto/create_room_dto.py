from typing import Optional

from pydantic import BaseModel, Field, field_validator

from dto.room_dto import RoomOut


class CreateRoomRequest(BaseModel):
    name: str = Field(min_length=1, description="Название комнаты")
    description: Optional[str] = None
    capacity: Optional[int] = None

    @field_validator("name", mode="before")
    def name_no_empty(cls, value) -> str:
        if not value or not value.strip():
            raise ValueError("Название комнаты не может быть пустым")
        return value.strip()
class CreateRoomResponse(BaseModel):
    room: RoomOut