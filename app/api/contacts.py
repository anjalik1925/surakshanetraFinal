"""/contacts — CRUD for emergency contacts."""
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user_id
from app.db.mongo import contacts_col
from app.models.schemas import ContactCreate, ContactDoc

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("", response_model=list[ContactDoc])
async def list_contacts(user_id: str = Depends(get_current_user_id)):
    items = [c async for c in contacts_col().find({"user_id": user_id})]
    for c in items:
        c.pop("_id", None)
    return items


@router.post("", response_model=ContactDoc)
async def add_contact(body: ContactCreate, user_id: str = Depends(get_current_user_id)):
    doc = ContactDoc(user_id=user_id, **body.model_dump())
    if doc.primary:
        await contacts_col().update_many({"user_id": user_id}, {"$set": {"primary": False}})
    await contacts_col().insert_one(doc.model_dump())
    return doc


@router.delete("/{contact_id}")
async def delete_contact(contact_id: str, user_id: str = Depends(get_current_user_id)):
    res = await contacts_col().delete_one({"contact_id": contact_id, "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"deleted": contact_id}


@router.post("/{contact_id}/primary", response_model=ContactDoc)
async def set_primary(contact_id: str, user_id: str = Depends(get_current_user_id)):
    await contacts_col().update_many({"user_id": user_id}, {"$set": {"primary": False}})
    await contacts_col().update_one(
        {"contact_id": contact_id, "user_id": user_id}, {"$set": {"primary": True}}
    )
    doc = await contacts_col().find_one({"contact_id": contact_id, "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Contact not found")
    doc.pop("_id", None)
    return doc