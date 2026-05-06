from pydantic import BaseModel

from dto.slot_dto import SlotOut


class GetSlotsResponse(BaseModel):
    slots: list[SlotOut]