from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from controllers.slot_controller import get_slot_repository
from dependencies.auth_dependency import check_required_role
from dto.cancel_booking_dto import CancelBookingResponse
from dto.create_booking_dto import CreateBookingRequest, CreateBookingResponse
from dto.get_booking_by_user_dto import GetBookingsByUserResponse
from dto.get_booking_dto import GetBookingResponse
from entities.user_entity import UserRoleEnum
from exception import AppException
from lib.db_lib import get_db
from repositories.booking_repository import BookingRepository
from repositories.slot_repository import SlotRepository
from services.booking_service import BookingService

router = APIRouter(prefix="/bookings", tags=["booking"])

def get_booking_repository(session: AsyncSession = Depends(get_db)) -> BookingRepository:
    return BookingRepository(session)

def get_booking_service(
    booking_repository: BookingRepository = Depends(get_booking_repository),
    slot_repository: SlotRepository = Depends(get_slot_repository)
) -> BookingService:
    return BookingService(booking_repository, slot_repository)

@router.post("/create", response_model=CreateBookingResponse, status_code=status.HTTP_201_CREATED)
async def createBooking(
    newBookingData: CreateBookingRequest,
    current_user = Depends(check_required_role(UserRoleEnum.USER)),
    booking_service: BookingService = Depends(get_booking_service)
):
    new_booking = await booking_service.createOne(newBookingData, current_user["user_id"])

    return CreateBookingResponse(booking=new_booking)

@router.get("/list", response_model=GetBookingResponse)
async def getBookings(
    page: Optional[int] = Query(default=1),
    pageSize: Optional[int] = Query(default=20),
    _ = Depends(check_required_role(UserRoleEnum.ADMIN)),
    booking_service: BookingService = Depends(get_booking_service)
):
    # валидация query параметров
    if page < 1 or pageSize > 100:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            code="INVALID_REQUEST", 
            message="page must be at least 1 and pageSize must not exceed 100"
        )
    
    result = await booking_service.getBookingsWithPagination(page, pageSize)

    return GetBookingResponse(bookings=result["bookings"], pagination=result["pagination"])

@router.get("/my", response_model=GetBookingsByUserResponse)
async def getBookingsByUser(
    usr = Depends(check_required_role(UserRoleEnum.USER)),
    booking_service: BookingService = Depends(get_booking_service)
):
    bookings = await booking_service.getFuturesBookingsByUser(usr["user_id"])
    return GetBookingsByUserResponse(bookings=bookings)

@router.post("/{bookingId}/cancel", response_model=CancelBookingResponse)
async def cancelBooking(
    bookingId: UUID,
    usr = Depends(check_required_role(UserRoleEnum.USER)),
    booking_service: BookingService = Depends(get_booking_service)
):
    booking = await booking_service.cancelBooking(usr["user_id"], bookingId)
    return CancelBookingResponse(booking=booking)