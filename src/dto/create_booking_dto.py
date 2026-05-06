from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from dto.booking_dto import BookingOut


class CreateBookingRequest(BaseModel):
    slotId: UUID
    createConferenceLink: Optional[bool] = False

class CreateBookingResponse(BaseModel):
    booking: BookingOut