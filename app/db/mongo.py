"""
Motor (async MongoDB) client + collection accessors.
Handles connection, database instance, and indexes.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo import ASCENDING, DESCENDING
from app.core.config import get_settings

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


# ✅ Get DB instance (singleton pattern)
def get_db() -> AsyncIOMotorDatabase:
    global _client, _db

    if _db is None:
        settings = get_settings()

        _client = AsyncIOMotorClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=5000,  # fail fast if DB not reachable
        )

        _db = _client[settings.MONGO_DB]

    return _db


# ✅ Optional: check connection (useful for startup)
async def check_db_connection():
    db = get_db()
    await db.command("ping")  # will raise error if connection fails


# ✅ Create indexes (run once at startup)
async def ensure_indexes() -> None:
    db = get_db()

    # Users
    await db.users.create_index("email", unique=True)
    await db.users.create_index("phone", unique=True, sparse=True)

    # Contacts
    await db.emergency_contacts.create_index("user_id")

    # Sessions
    await db.sessions.create_index("user_id")

    # Interaction Events
    await db.interaction_events.create_index(
        [("session_id", ASCENDING), ("timestamp", DESCENDING)]
    )

    # Alerts
    await db.alerts.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)]
    )


# ✅ Collection accessors (IMPORTANT: always call with ())
def users_col() -> AsyncIOMotorCollection:
    return get_db().users


def contacts_col() -> AsyncIOMotorCollection:
    return get_db().emergency_contacts


def sessions_col() -> AsyncIOMotorCollection:
    return get_db().sessions


def events_col() -> AsyncIOMotorCollection:
    return get_db().interaction_events


def alerts_col() -> AsyncIOMotorCollection:
    return get_db().alerts