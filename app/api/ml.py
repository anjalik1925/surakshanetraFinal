from fastapi import APIRouter
from app.services.ml_service import ml_service

router = APIRouter(prefix="/ml", tags=["ML"])


@router.post("/predict")
async def predict(data: dict):
    skeleton = data.get("skeleton")

    if not skeleton:
        return {"error": "No skeleton provided"}

    result = ml_service.predict(skeleton)

    return result