from pydantic import BaseModel

from dto.booking_dto import BookingOut


class GetBookingsByUserResponse(BaseModel):
    bookings: list[BookingOut]