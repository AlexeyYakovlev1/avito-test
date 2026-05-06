from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies.auth_dependency import check_required_role, get_usr
from dto.all_rooms_dto import AllRoomsResponse
from dto.create_room_dto import CreateRoomRequest, CreateRoomResponse
from entities.user_entity import UserRoleEnum
from lib.db_lib import get_db
from repositories.room_repository import RoomRepository
from services.room_service import RoomService

router = APIRouter(prefix="/rooms", tags=["rooms"])

def get_room_repository(session: AsyncSession = Depends(get_db)) -> RoomRepository:
    return RoomRepository(session)

def get_room_service(room_repository: RoomRepository = Depends(get_room_repository)) -> RoomService:
    return RoomService(room_repository)

@router.get("/list", response_model=AllRoomsResponse)
async def getAllRooms(
    _ = Depends(get_usr),
    room_service: RoomService = Depends(get_room_service)
):
    rooms = await room_service.getAll()

    return AllRoomsResponse(rooms=rooms)

@router.post("/create", response_model=CreateRoomResponse, status_code=status.HTTP_201_CREATED)
async def createRoom(
    newRoomData: CreateRoomRequest,
    usr = Depends(check_required_role(UserRoleEnum.ADMIN)),
    room_service: RoomService = Depends(get_room_service)
):
    new_room = await room_service.createOne(newRoomData, usr["user_id"])
    return CreateRoomResponse(room=new_room)