from datetime import datetime, timezone
from uuid import UUID

from fastapi import status

from dto.create_booking_dto import CreateBookingRequest
from exception import AppException
from repositories.booking_repository import BookingRepository
from repositories.slot_repository import SlotRepository


class BookingService:
    def __init__(self, booking_repository: BookingRepository, slot_repository: SlotRepository):
        self.booking_repository = booking_repository
        self.slot_repository = slot_repository

    async def cancelBooking(self, usrId: UUID, bookingId: UUID):
        # проверяем существование брони
        booking_exists = await self.booking_repository.existsById(bookingId)
        if booking_exists is False:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="BOOKING_NOT_FOUND", 
                message="booking not found"
            )
        
        # проверка владельца брони
        owner_id = await self.booking_repository.getUserIdByBookingId(bookingId)
        if str(owner_id) != str(usrId):
            raise AppException(
                status_code=status.HTTP_403_FORBIDDEN, 
                code="FORBIDDEN", 
                message="forbidden"
            )
        
        # отменяем бронь
        updated_booking = await self.booking_repository.cancelBooking(bookingId)

        return updated_booking

    async def getFuturesBookingsByUser(self, usrId: UUID):
        now_as_utc = datetime.now(timezone.utc)
        bookings = await self.booking_repository.getFuturesByUserId(usrId, now_as_utc)

        return bookings

    async def getBookingsWithPagination(self, page: int, pageSize: int):
        offset = (page - 1) * pageSize
        
        # получаем записи
        bookings = await self.booking_repository.getBookings(offset, pageSize)
        
        # получаем общее кол-во записей
        total_bookings_count = await self.booking_repository.getTotalCount()

        next_pagination_info = {
            "page": page,
            "pageSize": pageSize,
            "total": total_bookings_count
        }

        return { "bookings": bookings, "pagination": next_pagination_info }

    async def createOne(self, payload: CreateBookingRequest, usrId: UUID):
        # Проверка на существование слота
        slot_exists = await self.slot_repository.existsById(payload.slotId)
        if slot_exists is False:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND, 
                code="SLOT_NOT_FOUND", 
                message="slot not found"
            )
        
        # Проверяем что слот актуален (по времени)
        now_as_utc = datetime.now(timezone.utc)
        slot_alive = await self.slot_repository.aliveByTime(payload.slotId, now_as_utc)
        if slot_alive is False:
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                code="INVALID_REQUEST",
                message="the slot is not relevant in time"
            )

        # Проверяем, что слот не занят (брони не существует для такого слота)
        booking_occupied = await self.booking_repository.occupied(payload.slotId)
        if booking_occupied:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT, 
                code="SLOT_ALREADY_BOOKED", 
                message="slot occupied"
            )

        # Создаем слот
        new_booking = await self.booking_repository.createOne(payload, usrId)

        return new_booking