from datetime import time  # чтобы строчки с временем (18:00, или 19:00) корректно сохранялись в бд
from typing import List

from pydantic import BaseModel, Field, conint

from dto.schedule_dto import ScheduleOut


class CreateScheduleRequest(BaseModel):
    daysOfWeek: List[conint(ge=1, le=7)] = Field(..., min_length=1)
    startTime: time
    endTime: time

class CreateScheduleResponse(BaseModel):
    schedule: ScheduleOut