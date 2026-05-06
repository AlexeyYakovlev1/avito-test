from pydantic import BaseModel

from dto.booking_dto import BookingOut
from dto.pagination_dto import PaginationOut


class GetBookingResponse(BaseModel):
    bookings: list[BookingOut]
    pagination: PaginationOut