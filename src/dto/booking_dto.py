from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from entities.booking_entity import BookingStatus


class BookingOut(BaseModel):
    id: UUID
    slot_id: UUID = Field(serialization_alias="slotId")
    user_id: UUID = Field(serialization_alias="userId")
    status: BookingStatus = BookingStatus.ACTIVE
    conference_link: str | None = Field(serialization_alias="conferenceLink")
    created_at: datetime = Field(serialization_alias="createdAt")

    model_config = { "from_attributes": True } 