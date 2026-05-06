from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class RoomOut(BaseModel):
    id: UUID
    name: str
    description: str | None
    capacity: int | None
    created_at: datetime = Field(serialization_alias="createdAt")

    model_config = { "from_attributes": True } 