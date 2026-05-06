from pydantic import BaseModel

from dto.booking_dto import BookingOut


class CancelBookingResponse(BaseModel):
    booking: BookingOut