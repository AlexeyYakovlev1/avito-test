import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from entities.base_entity import Base


class BookingStatus(enum.StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True, nullable=False)
    slot_id = Column(UUID(as_uuid=True), ForeignKey("slots.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(Enum(BookingStatus), nullable=False, default=BookingStatus.ACTIVE)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    conference_link = Column(String, nullable=True)

    slot = relationship("Slot", back_populates="booking")
    user = relationship("User", back_populates="bookings")

    __table_args__ = (
        Index(
            "ix_booking_slot_active", 
            "slot_id", 
            unique=True, 
            postgresql_where=(status == BookingStatus.ACTIVE)
        ),
    )