from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime, time

# Fix the import - Flight is defined in database.py
from database import get_db, Flight
from schemas import FlightOut

router = APIRouter()


@router.get("", response_model=List[FlightOut])
def list_flights(db: Session = Depends(get_db)):
    """Return all flights ordered by departure time."""
    flights = db.query(Flight).order_by(Flight.departure_datetime).all()
    return flights


@router.get("/search", response_model=List[FlightOut])
def search_flights(
    origin: Optional[str] = Query(None, min_length=2, description="Departure city"),
    destination: Optional[str] = Query(None, min_length=2, description="Arrival city"),
    departure_date: Optional[date] = Query(None, description="Flight date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    """Search flights by origin, destination, and/or departure date."""
    query = db.query(Flight)

    if origin:
        query = query.filter(Flight.origin.ilike(f"%{origin.strip()}%"))
    if destination:
        query = query.filter(Flight.destination.ilike(f"%{destination.strip()}%"))
    if departure_date:
        # Create datetime range for the full day
        start_datetime = datetime.combine(departure_date, time.min)
        end_datetime = datetime.combine(departure_date, time.max)
        query = query.filter(Flight.departure_datetime.between(start_datetime, end_datetime))

    results = query.order_by(Flight.departure_datetime).all()

    if not results:
        raise HTTPException(
            status_code=404,
            detail="No flights found matching your search criteria."
        )

    return results


@router.get("/{flight_id}", response_model=FlightOut)
def get_flight(flight_id: str, db: Session = Depends(get_db)):
    """Get a single flight by ID."""
    flight = db.query(Flight).filter(Flight.id == flight_id.upper()).first()
    if not flight:
        raise HTTPException(status_code=404, detail=f"Flight {flight_id} not found.")
    return flight