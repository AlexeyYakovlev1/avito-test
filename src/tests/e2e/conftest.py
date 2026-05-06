import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from dto.create_schedule_dto import CreateScheduleRequest
from entities.base_entity import Base
from entities.booking_entity import Booking, BookingStatus
from entities.slot_entity import Slot
from lib.db_lib import get_db as get_session
from main import app
from repositories.room_repository import RoomRepository
from repositories.schedule_repository import ScheduleRepository
from repositories.slot_repository import SlotRepository
from services.slot_service import SlotService

TEST_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@db_test:5432/room_booking_test"

@pytest.fixture(autouse=True)
async def setup_db():
    engine = create_async_engine(TEST_DATABASE_URL, isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.connect() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest.fixture
async def db_session_factory(setup_db):
    engine = create_async_engine(TEST_DATABASE_URL)
    TestSession = async_sessionmaker(engine, expire_on_commit=False)
    yield TestSession
    await engine.dispose()

@pytest.fixture
async def client(db_session_factory):
    TestSession = db_session_factory  # переиспользуем фикстуру, не создаём новый engine

    async def override_get_session():
        async with TestSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    async def fake_enqueue_job(task_name, *args, **kwargs):
        if task_name == "generate_slots":
            async with TestSession() as session:
                slot_repo = SlotRepository(session)
                schedule_repo = ScheduleRepository(session)
                room_repo = RoomRepository(session)
                slot_service = SlotService(slot_repo, schedule_repo, room_repo)
                schedule_data_dict, schedule_id = args[0], args[1]
                schedule_data = CreateScheduleRequest(**schedule_data_dict)
                slots = slot_service.getSlotsBySchedule(schedule_data, schedule_id)
                await slot_service.createSlots(slots)

    mock_pool = AsyncMock()
    mock_pool.enqueue_job = fake_enqueue_job
    app.state.redis_pool = mock_pool

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()

async def create_past_slot(db_session_factory, schedule_id: str) -> str:
    async with db_session_factory() as session:
        past_start = datetime.now(timezone.utc) - timedelta(days=1)
        past_end = past_start + timedelta(minutes=30)
        slot = Slot(
            id=str(uuid.uuid4()),
            schedule_id=schedule_id,
            start_time=past_start,
            end_time=past_end
        )
        session.add(slot)
        await session.commit()
        return str(slot.id)

async def create_past_booking(db_session_factory, slot_id: str, user_id: str) -> str:
    async with db_session_factory() as session:
        booking = Booking(
            id=uuid.uuid4(),
            slot_id=uuid.UUID(slot_id),
            user_id=uuid.UUID(user_id),
            status=BookingStatus.ACTIVE,
            conference_link=None
        )
        session.add(booking)
        await session.commit()
        return str(booking.id)