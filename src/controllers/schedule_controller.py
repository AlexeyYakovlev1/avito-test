from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies.auth_dependency import check_required_role
from dto.create_schedule_dto import CreateScheduleRequest, CreateScheduleResponse
from entities.user_entity import UserRoleEnum
from exception import AppException
from lib.db_lib import get_db
from repositories.room_repository import RoomRepository
from repositories.schedule_repository import ScheduleRepository
from services.schedule_service import ScheduleService

router = APIRouter(prefix="/rooms/{roomId}/schedule", tags=["schedules"])

def get_schedule_repository(session: AsyncSession = Depends(get_db)) -> ScheduleRepository:
    return ScheduleRepository(session)

def get_room_repository(session: AsyncSession = Depends(get_db)) -> RoomRepository:
    return RoomRepository(session)

def get_schedule_service(
        schedule_repository: ScheduleRepository = Depends(get_schedule_repository),
        room_repository: RoomRepository = Depends(get_room_repository)
) -> ScheduleService:
    return ScheduleService(schedule_repository, room_repository)

@router.post("/create", response_model=CreateScheduleResponse, status_code=status.HTTP_201_CREATED)
async def createSchedule(
    roomId: str,
    newScheduleData: CreateScheduleRequest,
    request: Request,
    _ = Depends(check_required_role(UserRoleEnum.ADMIN)),
    schedule_service: ScheduleService = Depends(get_schedule_service)
):
    # Валидация времени (startTime, endTime). через pydantic не получается нормально проверить
    if newScheduleData.startTime >= newScheduleData.endTime:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_REQUEST",
            message="endTime must be greater than startTime"
        )
    
    # Создаем расписание
    new_schedule = await schedule_service.createOne(newScheduleData, str(roomId))

    # Генерация слотов в очередь arq
    await request.app.state.redis_pool.enqueue_job(
        "generate_slots",
        newScheduleData.model_dump(),
        new_schedule.id
    )

    # После создания расписания сразу отправляем на клиент
    return CreateScheduleResponse(schedule=new_schedule)