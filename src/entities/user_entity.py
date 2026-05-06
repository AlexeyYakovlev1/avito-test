import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Enum, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from entities.base_entity import Base


class UserRoleEnum(enum.StrEnum):
    ADMIN = "admin"
    USER = "user"

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=True)
    password = Column(String, nullable=True)
    role = Column(Enum(UserRoleEnum), nullable=False, default=UserRoleEnum.USER)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Отношения
    bookings = relationship("Booking", back_populates="user", cascade="all, delete-orphan")
    rooms = relationship("Room", back_populates="owner")