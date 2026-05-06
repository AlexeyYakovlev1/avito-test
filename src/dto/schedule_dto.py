from datetime import time
from typing import List
from uuid import UUID

from pydantic import BaseModel, Field


class ScheduleOut(BaseModel):
    id: UUID
    room_id: UUID = Field(serialization_alias="roomId")
    days_of_week: List[int] = Field(serialization_alias="daysOfWeek")
    start_time: time = Field(serialization_alias="startTime")
    end_time: time = Field(serialization_alias="endTime")

    model_config = { "from_attributes": True } 