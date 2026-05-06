from datetime import datetime

from sqlalchemy import and_, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from entities.booking_entity import Booking, BookingStatus
from entities.schedule_entity import Schedule
from entities.slot_entity import Slot


class SlotRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def aliveByTime(self, id: str, start_time: datetime) -> bool:
        query = select(
            exists().where(
                Slot.id == id,
                Slot.start_time > start_time
            )
        )
        result = await self.session.execute(query)

        return result.scalar()

    async def existsById(self, id: str) -> bool:
        query = select(exists().where(Slot.id == id))
        result = await self.session.execute(query)

        return result.scalar()

    async def getByScheduleIdAndDate(
        self, schedule_id: str, start_time: datetime, end_time: datetime
    ) -> list[Slot]:
        query = (
            select(Slot, Schedule.room_id)
            .join(Schedule, Slot.schedule_id == Schedule.id)
            .outerjoin(
                Booking,
                and_(
                    Booking.slot_id == Slot.id,
                    Booking.status == BookingStatus.ACTIVE
                )
            )
            .where(
                Slot.schedule_id == schedule_id,
                Slot.start_time >= start_time,
                Slot.end_time < end_time,
                Booking.id.is_(None) # нет активной брони
            )
        )
        result = await self.session.execute(query)
        return result.all()

    async def createFew(self, slots: list[Slot]):
        await self.session.run_sync(lambda session: session.bulk_insert_mappings(Slot, slots))
        await self.session.commit()