from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from dto.create_schedule_dto import CreateScheduleRequest
from entities.schedule_entity import Schedule


class ScheduleRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def getByRoomId(self, room_id: str) -> Schedule:
        query = select(Schedule).where(Schedule.room_id == room_id).limit(1)
        result = await self.session.execute(query)

        return result.scalar()

    async def getByDayOfWeek(self, day: int) -> list[Schedule]:
        query = select(Schedule).where(day in Schedule.days_of_week)
        result = await self.session.execute(query)
        return result.scalars().all()

    async def createOne(self, payload: CreateScheduleRequest, room_id: str) -> Schedule:
        new_schedule = Schedule(
            room_id = room_id,
            days_of_week = payload.daysOfWeek,
            start_time = payload.startTime,
            end_time = payload.endTime
        )

        self.session.add(new_schedule)
        await self.session.commit()
        await self.session.refresh(new_schedule)

        return new_schedule
    
    async def existsByRoomId(self, room_id: str) -> bool:
        query = select(exists().where(Schedule.room_id == room_id))
        result = await self.session.execute(query)

        return result.scalar()