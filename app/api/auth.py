"""/auth — signup, login, me."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from bson import ObjectId
from datetime import datetime
from pymongo.errors import DuplicateKeyError

from app.core.security import (
    create_access_token,
    get_current_user_id,
    hash_password,
    verify_password,
)
from app.db.mongo import users_col
from app.models.schemas import UserCreate, UserDoc, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


# =========================
# ✅ SIGNUP
# =========================
@router.post("/signup", response_model=UserPublic)
async def signup(body: UserCreate):
    collection = users_col()

    # Check if user exists
    existing = await collection.find_one({"email": body.email})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    doc = UserDoc(
        name=body.name,
        email=body.email,
        phone=body.phone,
        password_hash=hash_password(body.password),
    )

    try:
        result = await collection.insert_one({
            "name": doc.name,
            "email": doc.email,
            "phone": doc.phone,
            "password_hash": doc.password_hash,
            "created_at": datetime.utcnow()   # ✅ ADD THIS
        })
    except DuplicateKeyError as e:
        if "phone" in str(e):
            raise HTTPException(status_code=409, detail="Phone already registered")
        raise HTTPException(status_code=409, detail="Duplicate entry")

    user_id = str(result.inserted_id)

    return UserPublic(
        user_id=user_id,
        name=doc.name,
        email=doc.email,
        phone=doc.phone,
        created_at=datetime.utcnow()  # ✅ RETURN IT
    )


# =========================
# ✅ LOGIN
# =========================
@router.post("/login")
async def login(form: OAuth2PasswordRequestForm = Depends()):
    collection = users_col()

    user = await collection.find_one({"email": form.username})

    if not user or not verify_password(form.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user_id = str(user["_id"])

    token = create_access_token(user_id, {"email": user["email"]})

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# =========================
# ✅ GET CURRENT USER
# =========================
@router.get("/me", response_model=UserPublic)
async def me(user_id: str = Depends(get_current_user_id)):
    collection = users_col()

    try:
        user = await collection.find_one({"_id": ObjectId(user_id)})
    except:
        raise HTTPException(status_code=400, detail="Invalid user ID")

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserPublic(
        user_id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        phone=user.get("phone"),
        created_at=user.get("created_at")   # ✅ FIXED
    )