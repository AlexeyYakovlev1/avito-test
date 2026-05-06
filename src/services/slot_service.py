from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from fastapi import status

from dto.create_schedule_dto import CreateScheduleRequest
from dto.slot_dto import SlotOut
from entities.slot_entity import Slot
from exception import AppException
from repositories.room_repository import RoomRepository
from repositories.schedule_repository import ScheduleRepository
from repositories.slot_repository import SlotRepository


class SlotService:
    def __init__(
        self, 
        slot_repository: SlotRepository, 
        schedule_repository: ScheduleRepository, 
        room_repository: RoomRepository
    ):
        self.slot_repository = slot_repository
        self.schedule_repository = schedule_repository
        self.room_repository = room_repository

    async def getByDayOfWeek(self, date: date, room_id: UUID):
        # Проверка существования комнаты
        room_exists = await self.room_repository.existsById(room_id)
        if room_exists is False:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND, 
                code="ROOM_NOT_FOUND", 
                message="room not found"
            )

        # Проверка существования расписания по идентификатору комнаты
        schedule_exists = await self.schedule_repository.existsByRoomId(room_id)
        if schedule_exists is False:
            return []
        
        current_schedule = await self.schedule_repository.getByRoomId(room_id) # текущее расписание
        start_time = datetime.combine(date, time.min, tzinfo=timezone.utc) # начало 
        end_time = datetime.combine(date, time.max, tzinfo=timezone.utc) # конец

        # Находим слоты для текущего расписания по приходящей дате
        slots_with_room = await self.slot_repository.getByScheduleIdAndDate(
            str(current_schedule.id), 
            start_time, 
            end_time
        )

        return [
            SlotOut(id=slot.id, room_id=room_id, start_time=slot.start_time, end_time=slot.end_time)
            for slot, room_id in slots_with_room
        ]

    def getSlotsBySchedule(self, schedule: CreateScheduleRequest, schedule_id: str):
        today = datetime.now(timezone.utc).date()
        next_7_days_date = [today + timedelta(days=i) for i in range(7)]
        
        # Находим совпадающие дни
        matching_dates = [dt for dt in next_7_days_date if dt.isoweekday() in schedule.daysOfWeek]

        # Формируем диапазоны времени для слотов по 30 минут
        slots = []

        for match_date in matching_dates:
            start_time = datetime.combine(match_date, schedule.startTime, tzinfo=timezone.utc)
            end_time = datetime.combine(match_date, schedule.endTime, tzinfo=timezone.utc)
        
            while start_time < end_time:
                next_time = start_time + timedelta(minutes=30)
                if next_time > end_time:
                    break

                slots.append({ "schedule_id": schedule_id, "start_time": start_time, "end_time": next_time })
                start_time = next_time
        
        return slots
    
    async def createSlots(self, slots: list[Slot]):
        await self.slot_repository.createFew(slots)