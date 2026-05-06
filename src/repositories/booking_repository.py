from datetime import datetime
from uuid import UUID

from sqlalchemy import exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from dto.booking_dto import BookingOut
from dto.create_booking_dto import CreateBookingRequest
from entities.booking_entity import Booking, BookingStatus
from entities.slot_entity import Slot


class BookingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def cancelBooking(self, id: UUID):
        query = (
            update(Booking)
            .where(Booking.id == id)
            .values(status=BookingStatus.CANCELLED)
            .returning(Booking)
        )
        result = await self.session.execute(query)
        await self.session.commit()

        return result.scalar_one_or_none()

    async def getUserIdByBookingId(self, id: UUID):
        query = select(Booking.user_id).where(Booking.id == id).limit(1)
        result = await self.session.execute(query)

        return result.scalar()

    async def existsById(self, id: UUID) -> bool:
        query = select(exists().where(Booking.id == id))
        result = await self.session.execute(query)

        return result.scalar()

    async def getFuturesByUserId(self, usrId: UUID, today_time: datetime) -> list[BookingOut]:
        query = (
            select(Booking)
            .join(Booking.slot)
            .where(
                Booking.user_id == usrId,
                Slot.start_time >= today_time
            )
        )
        result = await self.session.execute(query)

        return result.scalars().all()

    async def getTotalCount(self) -> int:
        query = select(func.count()).select_from(Booking)
        result = await self.session.execute(query)

        return result.scalar()

    async def getBookings(self, offset: int, limit: int) -> list[BookingOut]:
        query = select(Booking).order_by(Booking.id).limit(limit).offset(offset)
        result = await self.session.execute(query)
        
        return result.scalars().all()

    async def occupied(self, slot_id: UUID) -> bool:
        query = select(
            exists().where(
                Booking.slot_id == slot_id,
                Booking.status == BookingStatus.ACTIVE
            )
        )
        result = await self.session.execute(query)

        return result.scalar()

    async def createOne(self, payload: CreateBookingRequest, usrId: UUID) -> Booking:
        new_booking = Booking(
            slot_id = payload.slotId,
            user_id = usrId
        )

        self.session.add(new_booking)
        await self.session.commit()
        await self.session.refresh(new_booking)

        return new_booking