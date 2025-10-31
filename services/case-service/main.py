"""
Case Management Service
Handles all case-related operations for personal injury law
"""
import sys
sys.path.insert(0, '/app')

from fastapi import FastAPI, Depends, HTTPException, status, Query
from typing import List, Optional
import uvicorn
from datetime import date

from shared.config import CaseServiceSettings
from shared.database import init_database, get_db
from shared.cache import init_cache
from shared.logging import configure_logging, get_logger
from shared.middleware import setup_middleware
from shared.validators import CaseValidator, AddressValidator, PhoneValidator

from schemas import (
    CaseCreate, CaseResponse, CaseUpdate,
    ClientCreate, ClientResponse, ClientUpdate,
    CaseEventCreate, CaseEventResponse,
    CaseNoteCreate, CaseNoteResponse,
    OpposingPartyCreate, OpposingPartyResponse
)
from crud import CaseCRUD, ClientCRUD, CaseEventCRUD, CaseNoteCRUD, OpposingPartyCRUD

settings = CaseServiceSettings()
configure_logging(settings.log_level, settings.log_format)
logger = get_logger(__name__)

app = FastAPI(
    title="PI Law Platform - Case Service",
    description="Case management for personal injury law",
    version="1.0.0"
)

setup_middleware(app, settings)
address_validator = AddressValidator(settings.google_maps_api_key)

@app.on_event("startup")
async def startup():
    logger.info("Starting Case Service...")
    db = init_database(settings)
    await db.connect()
    cache = init_cache(settings.redis_url, settings.redis_cache_ttl)
    await cache.connect()
    logger.info("Case Service started successfully")

@app.on_event("shutdown")
async def shutdown():
    logger.info("Shutting down Case Service...")
    from shared.database import get_database
    from shared.cache import get_cache
    await get_database().disconnect()
    await get_cache().disconnect()
    logger.info("Case Service stopped")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "case-service"}

@app.get("/ready")
async def readiness_check():
    return {"status": "ready", "service": "case-service"}

# Case endpoints
@app.post("/cases", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
async def create_case(case_data: CaseCreate, db = Depends(get_db)):
    """Create a new case"""
    try:
        # Generate case number if not provided
        if not case_data.case_number:
            case_data.case_number = CaseValidator.generate_case_number(
                state="GA",
                sequence=await CaseCRUD.get_next_sequence(db)
            )

        # Validate statute of limitations
        is_within, sol_date = CaseValidator.validate_statute_of_limitations(
            case_data.incident_date,
            "Georgia",
            case_data.case_type
        )

        if not is_within:
            logger.warning(f"Case created outside statute of limitations: {sol_date}")

        case = await CaseCRUD.create(db, case_data.dict())
        logger.info(f"Case created: {case.id}")
        return CaseResponse.from_orm(case)

    except Exception as e:
        logger.error(f"Case creation error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@app.get("/cases", response_model=List[CaseResponse])
async def list_cases(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status_filter: Optional[str] = None,
    attorney_id: Optional[str] = None,
    db = Depends(get_db)
):
    """List cases with filtering and pagination"""
    try:
        cases = await CaseCRUD.list(db, skip, limit, status_filter, attorney_id)
        return [CaseResponse.from_orm(case) for case in cases]
    except Exception as e:
        logger.error(f"List cases error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@app.get("/cases/{case_id}", response_model=CaseResponse)
async def get_case(case_id: str, db = Depends(get_db)):
    """Get case by ID"""
    case = await CaseCRUD.get_by_id(db, case_id)
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return CaseResponse.from_orm(case)

@app.put("/cases/{case_id}", response_model=CaseResponse)
async def update_case(case_id: str, case_data: CaseUpdate, db = Depends(get_db)):
    """Update case"""
    case = await CaseCRUD.update(db, case_id, case_data.dict(exclude_unset=True))
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    logger.info(f"Case updated: {case_id}")
    return CaseResponse.from_orm(case)

@app.delete("/cases/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_case(case_id: str, db = Depends(get_db)):
    """Soft delete case"""
    await CaseCRUD.soft_delete(db, case_id)
    logger.info(f"Case deleted: {case_id}")

# Client endpoints
@app.post("/clients", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(client_data: ClientCreate, db = Depends(get_db)):
    """Create a new client with validation"""
    try:
        # Validate email if provided
        if client_data.email:
            from shared.validators import EmailValidator
            is_valid, normalized = EmailValidator.validate(client_data.email)
            if not is_valid:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email")
            client_data.email = normalized

        # Validate phone
        if client_data.phone_primary:
            is_valid, formatted = PhoneValidator.validate_us_phone(client_data.phone_primary)
            if not is_valid:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid phone number")
            client_data.phone_primary = formatted

        # Validate address
        address_data = {
            "address_line1": client_data.address_line1,
            "address_line2": client_data.address_line2,
            "city": client_data.city,
            "state": client_data.state,
            "zip_code": client_data.zip_code
        }
        is_valid, verified_address = await address_validator.verify_address(address_data)
        if not is_valid:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid address")

        client = await ClientCRUD.create(db, client_data.dict())
        logger.info(f"Client created: {client.id}")
        return ClientResponse.from_orm(client)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Client creation error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@app.get("/clients/{client_id}", response_model=ClientResponse)
async def get_client(client_id: str, db = Depends(get_db)):
    """Get client by ID"""
    client = await ClientCRUD.get_by_id(db, client_id)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    return ClientResponse.from_orm(client)

# Case events
@app.post("/cases/{case_id}/events", response_model=CaseEventResponse, status_code=status.HTTP_201_CREATED)
async def create_case_event(case_id: str, event_data: CaseEventCreate, db = Depends(get_db)):
    """Add event to case timeline"""
    event = await CaseEventCRUD.create(db, case_id, event_data.dict())
    logger.info(f"Case event created for case {case_id}")
    return CaseEventResponse.from_orm(event)

@app.get("/cases/{case_id}/events", response_model=List[CaseEventResponse])
async def list_case_events(case_id: str, db = Depends(get_db)):
    """List all events for a case"""
    events = await CaseEventCRUD.list_by_case(db, case_id)
    return [CaseEventResponse.from_orm(event) for event in events]

# Case notes
@app.post("/cases/{case_id}/notes", response_model=CaseNoteResponse, status_code=status.HTTP_201_CREATED)
async def create_case_note(case_id: str, note_data: CaseNoteCreate, db = Depends(get_db)):
    """Add note to case"""
    note = await CaseNoteCRUD.create(db, case_id, note_data.dict())
    logger.info(f"Case note created for case {case_id}")
    return CaseNoteResponse.from_orm(note)

@app.get("/cases/{case_id}/notes", response_model=List[CaseNoteResponse])
async def list_case_notes(case_id: str, db = Depends(get_db)):
    """List all notes for a case"""
    notes = await CaseNoteCRUD.list_by_case(db, case_id)
    return [CaseNoteResponse.from_orm(note) for note in notes]

if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.app_host, port=8002, reload=settings.app_debug)
