"""Pydantic schemas for case service"""
from typing import Optional
from datetime import date, datetime
from pydantic import BaseModel, Field
import uuid

class CaseCreate(BaseModel):
    case_number: Optional[str] = None
    title: str
    case_type: str
    incident_date: date
    jurisdiction: str = "Georgia"
    assigned_attorney_id: Optional[uuid.UUID] = None

class CaseUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    settlement_value: Optional[float] = None

class CaseResponse(BaseModel):
    id: uuid.UUID
    case_number: str
    title: str
    case_type: str
    status: str
    incident_date: date
    created_at: datetime

    class Config:
        from_attributes = True
        orm_mode = True

class ClientCreate(BaseModel):
    first_name: str
    last_name: str
    email: Optional[str] = None
    phone_primary: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: str = "GA"
    zip_code: Optional[str] = None

class ClientUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None

class ClientResponse(BaseModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    email: Optional[str]
    phone_primary: Optional[str]

    class Config:
        from_attributes = True
        orm_mode = True

class CaseEventCreate(BaseModel):
    event_type: str
    title: str
    description: Optional[str] = None
    event_date: datetime

class CaseEventResponse(BaseModel):
    id: uuid.UUID
    event_type: str
    title: str
    event_date: datetime

    class Config:
        from_attributes = True

class CaseNoteCreate(BaseModel):
    content: str
    note_type: str = "general"
    is_confidential: bool = False

class CaseNoteResponse(BaseModel):
    id: uuid.UUID
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

class OpposingPartyCreate(BaseModel):
    party_type: str
    name: str

class OpposingPartyResponse(BaseModel):
    id: uuid.UUID
    name: str

    class Config:
        from_attributes = True
