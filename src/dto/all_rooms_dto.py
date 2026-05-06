from typing import List

from pydantic import BaseModel

from dto.room_dto import RoomOut


class AllRoomsResponse(BaseModel):
    rooms: List[RoomOut]