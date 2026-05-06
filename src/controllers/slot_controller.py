from datetime import date as dt
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies.auth_dependency import get_usr
from dto.get_slots_dto import GetSlotsResponse
from lib.db_lib import get_db
from repositories.room_repository import RoomRepository
from repositories.schedule_repository import ScheduleRepository
from repositories.slot_repository import SlotRepository
from services.slot_service import SlotService

router = APIRouter(prefix="/rooms/{roomId}/slots", tags=["slots"])

def get_schedule_repository(session: AsyncSession = Depends(get_db)) -> ScheduleRepository:
    return ScheduleRepository(session)

def get_slot_repository(session: AsyncSession = Depends(get_db)) -> SlotRepository:
    return SlotRepository(session)

def get_room_repository(session: AsyncSession = Depends(get_db)) -> RoomRepository:
    return RoomRepository(session)

def get_slot_service(
    schedule_repository: ScheduleRepository = Depends(get_schedule_repository),
    slot_repository: SlotRepository = Depends(get_slot_repository),
    room_repository: RoomRepository = Depends(get_room_repository)
) -> SlotService:
    return SlotService(slot_repository, schedule_repository, room_repository)

@router.get("/list", response_model=GetSlotsResponse)
async def getSlots(
    roomId: UUID,
    date: dt = Query(..., description="Валидный формат для date: YYYY-MM-DD"),
    _ = Depends(get_usr),
    slot_service: SlotService = Depends(get_slot_service)
):  
    slots = await slot_service.getByDayOfWeek(date, roomId)

    return GetSlotsResponse(slots=slots)
    