from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SlotOut(BaseModel):
    id: UUID
    room_id: UUID = Field(serialization_alias="roomId")
    start_time: datetime = Field(serialization_alias="start")
    end_time: datetime = Field(serialization_alias="end")

    model_config = { "from_attributes": True }