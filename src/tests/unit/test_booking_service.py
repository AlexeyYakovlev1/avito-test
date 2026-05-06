from unittest.mock import AsyncMock
from uuid import UUID
from uuid import uuid4 as generate_uuid

import pytest
from fastapi import status

from dto.create_booking_dto import CreateBookingRequest
from entities.booking_entity import Booking, BookingStatus
from exception import AppException
from services.booking_service import BookingService


@pytest.fixture
def booking_service():
    slot_repository = AsyncMock()
    booking_repository = AsyncMock()
    return BookingService(booking_repository, slot_repository)

# создаем бронь со всеми валидными данными
@pytest.mark.asyncio
async def test_create_booking(booking_service):
    slot_id = generate_uuid()
    payload = CreateBookingRequest(slotId=slot_id)
    usr_id = generate_uuid()

    new_booking = Booking(
        id=generate_uuid(),
        slot_id=slot_id,
        user_id=usr_id,
        status=BookingStatus.ACTIVE
    )

    booking_service.slot_repository.existsById.return_value = True
    booking_service.slot_repository.aliveByTime.return_value = True
    booking_service.booking_repository.occupied.return_value = False
    booking_service.booking_repository.createOne.return_value = new_booking

    result = await booking_service.createOne(payload, usr_id)

    assert isinstance(result.id, UUID)

# при создании брони слота не существует
@pytest.mark.asyncio
async def test_create_booking_slot_not_found(booking_service):
    slot_id = generate_uuid()
    payload = CreateBookingRequest(slotId=slot_id)
    usr_id = generate_uuid()

    booking_service.slot_repository.existsById.return_value = False

    with pytest.raises(AppException) as exc:
        await booking_service.createOne(payload, usr_id)
    
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc.value.code == "SLOT_NOT_FOUND"
    assert exc.value.message == "slot not found"

    booking_service.slot_repository.aliveByTime.assert_not_called()
    booking_service.booking_repository.occupied.assert_not_called()
    booking_service.booking_repository.createOne.assert_not_called()

# при создании брони слот не актуален по времени
@pytest.mark.asyncio
async def test_create_booking_slot_not_alive(booking_service):
    slot_id = generate_uuid()
    payload = CreateBookingRequest(slotId=slot_id)
    usr_id = generate_uuid()

    booking_service.slot_repository.existsById.return_value = True
    booking_service.slot_repository.aliveByTime.return_value = False

    with pytest.raises(AppException) as exc:
        await booking_service.createOne(payload, usr_id)
    
    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
    assert exc.value.code == "INVALID_REQUEST"
    assert exc.value.message == "the slot is not relevant in time"

    booking_service.booking_repository.occupied.assert_not_called()
    booking_service.booking_repository.createOne.assert_not_called()

# при создании брони слот занят
@pytest.mark.asyncio
async def test_create_booking_slot_occupied(booking_service):
    slot_id = generate_uuid()
    payload = CreateBookingRequest(slotId=slot_id)
    usr_id = generate_uuid()

    booking_service.slot_repository.existsById.return_value = True
    booking_service.slot_repository.aliveByTime.return_value = True
    booking_service.booking_repository.occupied.return_value = True

    with pytest.raises(AppException) as exc:
        await booking_service.createOne(payload, usr_id)
    
    assert exc.value.status_code == status.HTTP_409_CONFLICT
    assert exc.value.code == "SLOT_ALREADY_BOOKED"
    assert exc.value.message == "slot occupied"

    booking_service.booking_repository.createOne.assert_not_called()

# получаем список броней
@pytest.mark.asyncio
async def test_get_bookings_with_pagination(booking_service):
    page = 1
    pageSize = 20
    
    total_bookings = 150
    slot_id_1 = generate_uuid()
    slot_id_2 = generate_uuid()
    user_id = generate_uuid()

    bookings = [
        Booking(
            id=generate_uuid(),
            slot_id=slot_id_1,
            user_id=user_id,
            status=BookingStatus.ACTIVE,
            conference_link=None
        ),
        Booking(
            id=generate_uuid(),
            slot_id=slot_id_2,
            user_id=user_id,
            status=BookingStatus.ACTIVE,
            conference_link=None
        )
    ]

    booking_service.booking_repository.getBookings.return_value = bookings
    booking_service.booking_repository.getTotalCount.return_value = total_bookings

    result = await booking_service.getBookingsWithPagination(page, pageSize)

    assert "bookings" in result and "pagination" in result
    assert len(result["bookings"]) == len(bookings)
    assert "page" in result["pagination"] and "pageSize" in result["pagination"] and "total" in result["pagination"]
    assert result["pagination"]["total"] == total_bookings

# получаем будущие брони (по времени) для определенного пользователя (текущего)
@pytest.mark.asyncio
async def test_get_futures_bookings_by_user(booking_service):
    usr_id = generate_uuid()
    slot_id = generate_uuid()

    bookings = [
        Booking(
            id=generate_uuid(),
            slot_id=slot_id,
            user_id=usr_id,
            status=BookingStatus.ACTIVE,
            conference_link=None
        )
    ]

    booking_service.booking_repository.getFuturesByUserId.return_value = bookings

    result = await booking_service.getFuturesBookingsByUser(usr_id)

    assert len(result) == len(bookings)
    assert isinstance(result[0].id, UUID)

# валидная отмена брони
@pytest.mark.asyncio
async def test_cancel_booking(booking_service):
    usr_id = generate_uuid()
    booking_id = generate_uuid()
    slot_id = generate_uuid()

    canceled_booking = Booking(
        id=booking_id,
        slot_id=slot_id,
        user_id=usr_id,
        status=BookingStatus.CANCELLED
    )

    booking_service.booking_repository.existsById.return_value = True
    booking_service.booking_repository.getUserIdByBookingId.return_value = usr_id
    booking_service.booking_repository.cancelBooking.return_value = canceled_booking

    result = await booking_service.cancelBooking(usr_id, booking_id)

    assert isinstance(result.id, UUID)
    assert result.status == BookingStatus.CANCELLED

# при отмене брони, брони не существует
@pytest.mark.asyncio
async def test_cancel_booking_not_found(booking_service):
    usr_id = generate_uuid()
    booking_id = generate_uuid()

    booking_service.booking_repository.existsById.return_value = False

    with pytest.raises(AppException) as exc:
        await booking_service.cancelBooking(usr_id, booking_id)

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc.value.code == "BOOKING_NOT_FOUND"
    assert exc.value.message == "booking not found"

    booking_service.booking_repository.getUserIdByBookingId.assert_not_called()
    booking_service.booking_repository.cancelBooking.assert_not_called()

# при отмене брони владелец другой
@pytest.mark.asyncio
async def test_cancel_booking_forbidden(booking_service):
    usr_id = generate_uuid()
    booking_id = generate_uuid()

    booking_service.booking_repository.existsById.return_value = True
    booking_service.booking_repository.getUserIdByBookingId.return_value = generate_uuid()

    with pytest.raises(AppException) as exc:
        await booking_service.cancelBooking(usr_id, booking_id)

    assert exc.value.status_code == status.HTTP_403_FORBIDDEN
    assert exc.value.code == "FORBIDDEN"
    assert exc.value.message == "forbidden"

    booking_service.booking_repository.cancelBooking.assert_not_called()