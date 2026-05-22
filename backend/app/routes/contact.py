from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import models
from app.db.database import get_db

router = APIRouter()


class ContactRequest(BaseModel):
    name: str
    email: str
    subject: str
    message: str


@router.post("/")
async def submit_contact(payload: ContactRequest, db: Session = Depends(get_db)):
    if not payload.name.strip() or not payload.email.strip() or not payload.message.strip():
        raise HTTPException(status_code=422, detail="Name, email, and message are required.")

    contact = models.ContactMessage(
        id=str(uuid.uuid4()),
        name=payload.name.strip(),
        email=payload.email.strip().lower(),
        subject=payload.subject.strip() or "General Inquiry",
        message=payload.message.strip(),
    )
    db.add(contact)
    db.commit()
    return {"success": True, "message": "Message received. We'll get back to you within 24 hours."}
