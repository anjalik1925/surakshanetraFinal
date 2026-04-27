from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from bson import ObjectId
from datetime import datetime

from app.db.mongo import sessions_col

router = APIRouter(prefix="/sessions", tags=["Sessions"])

# ✅ Get collection
collection = sessions_col()


# ✅ Request Body Model (IMPORTANT FIX)
class SessionCreate(BaseModel):
    user_id: str


# ✅ Create Session (FIXED)
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_session(data: SessionCreate):
    session = {
        "user_id": data.user_id,
        "created_at": datetime.utcnow(),
        "status": "active"
    }

    result = await collection.insert_one(session)
    session["_id"] = str(result.inserted_id)

    return {"message": "Session created", "session": session}


# ✅ Get All Sessions
@router.get("/")
async def get_all_sessions():
    sessions = []

    async for s in collection.find():
        s["_id"] = str(s["_id"])
        sessions.append(s)

    return {"sessions": sessions}


# ✅ Get Session by ID
@router.get("/{session_id}")
async def get_session(session_id: str):
    try:
        session = await collection.find_one({"_id": ObjectId(session_id)})
    except:
        raise HTTPException(status_code=400, detail="Invalid session ID")

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session["_id"] = str(session["_id"])
    return session


# ✅ Delete Session
@router.delete("/{session_id}")
async def delete_session(session_id: str):
    try:
        result = await collection.delete_one({"_id": ObjectId(session_id)})
    except:
        raise HTTPException(status_code=400, detail="Invalid session ID")

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Session not found")

    return {"message": "Session deleted"}