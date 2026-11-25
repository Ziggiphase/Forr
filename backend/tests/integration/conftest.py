import os
import uuid
from datetime import date

import pytest
from sqlalchemy import create_engine, text

if not os.environ.get("TEST_DATABASE_URL"):
    pytest.skip("TEST_DATABASE_URL not set: skipping database tests", allow_module_level=True)

from alembic import command
from alembic.config import Config

from app.database import async_session, engine
from app.models.business import Business
from app.models.user import User

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    """Build the schema with Alembic, exactly as a real deploy would."""
    cfg = Config(os.path.join(BACKEND_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND_DIR, "alembic"))
    cfg.set_main_option("sqlalchemy.url", os.environ["TEST_DATABASE_URL"].replace("%", "%%"))
    command.upgrade(cfg, "head")
    yield


@pytest.fixture(autouse=True)
async def clean_tables():
    sync = create_engine(os.environ["TEST_DATABASE_URL"])
    with sync.begin() as conn:
        tables = conn.execute(
            text("select tablename from pg_tables where schemaname='public' and tablename <> 'alembic_version'")
        ).scalars().all()
        conn.execute(text(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE"))
    sync.dispose()
    yield
    # The app's async engine is shared; drop its connections so the next test's event loop starts clean.
    await engine.dispose()


@pytest.fixture
async def business():
    async with async_session() as db:
        owner = User(
            name="Ada Owner",
            email=f"owner-{uuid.uuid4().hex[:8]}@example.com",
            password_hash="x",
            dob=date(1995, 1, 1),
            nationality="Nigerian",
            gender="female",
            state="Oyo",
            address="Ibadan",
            phone_number="+2348000000000",
            is_active=True,
            is_email_verified=True,
        )
        db.add(owner)
        await db.flush()
        biz = Business(
            owner_id=owner.id,
            name="Ada's Bags",
            business_type="retail",
            integration_types=["telegram"],
            address="Bodija Market",
            size="small",
            service_mode="both",
        )
        db.add(biz)
        await db.commit()
        await db.refresh(biz)
        return biz
