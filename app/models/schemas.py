"""Pydantic models for MongoDB collections and API payloads."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field
from uuid import uuid4


# ---------- Users ----------
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


# ✅ Public response (API output)
class UserPublic(BaseModel):
    user_id: str                 # ← will map to Mongo _id
    name: str
    email: EmailStr
    phone: Optional[str] = None
    created_at: Optional[datetime] = None   # ✅ avoid crash


# ✅ DB model (internal)
class UserDoc(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    password_hash: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ---------- Emergency contacts ----------
class ContactCreate(BaseModel):
    name: str
    phone: str
    relation: Optional[str] = None
    primary: bool = False


class ContactDoc(ContactCreate):
    contact_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str


# ---------- Sessions ----------
class SessionDoc(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    active_persons: list[str] = Field(default_factory=list)


# ---------- Interaction events ----------
Label = Literal["normal", "suspicious", "risky"]
Status = Literal["Normal", "Suspicious", "Risk"]
Interaction = Literal["conversation", "approaching", "aggressive", "idle"]


class InteractionEventDoc(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    session_id: str
    user_id: str
    timestamp: int
    persons: list[str]
    distance: float
    motion: float
    risk_score: float
    confidence: float
    label: Label
    interaction: Interaction


# ---------- Alerts ----------
class AlertDoc(BaseModel):
    alert_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    session_id: str
    event_id: str
    location: Optional[dict] = None
    status: Literal["active", "resolved", "cancelled"] = "active"
    notified_contacts: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None


# ---------- WebSocket payloads ----------
class PersonFrame(BaseModel):
    id: str
    keypoints: list[list[float]]


class FramePacket(BaseModel):
    session_id: str
    persons: list[PersonFrame]
    timestamp: int
    location: Optional[dict] = None


class PersonRole(BaseModel):
    id: str
    role: Literal["safe", "monitor", "threat"]


class AnalysisResponse(BaseModel):
    status: Status
    distance: float
    motion: float
    risk_score: float
    confidence: float
    interaction: Interaction
    persons: list[PersonRole]
    alert_id: Optional[str] = None