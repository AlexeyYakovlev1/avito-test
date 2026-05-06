from arq import func
from arq.connections import RedisSettings

from config import settings
from dto.create_schedule_dto import CreateScheduleRequest
from lib.db_lib import get_db
from repositories.room_repository import RoomRepository
from repositories.schedule_repository import ScheduleRepository
from repositories.slot_repository import SlotRepository
from services.slot_service import SlotService


async def generate_slots_task(_, schedule_data_dict: dict, schedule_id: str):
    async for session in get_db():
        slot_repo = SlotRepository(session)
        schedule_repo = ScheduleRepository(session)
        room_repo = RoomRepository(session)

        slot_service = SlotService(slot_repo, schedule_repo, room_repo)
        schedule_data = CreateScheduleRequest(**schedule_data_dict)
        slots = slot_service.getSlotsBySchedule(schedule_data, schedule_id)
        
        await slot_service.createSlots(slots)
        
        break
    
    return "slots created"

class WorkerSettings:
    functions = [func(generate_slots_task, name="generate_slots")]
    redis_settings = RedisSettings(
        host=settings.CACHE_HOST,
        port=settings.CACHE_PORT,
        database=0
    )