from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
import string
import random
from datetime import datetime

from database import get_db, Flight, Booking, BookingStatus
from schemas import BookingCreate, BookingOut

router = APIRouter()


def _generate_reference() -> str:
    """Generate a unique 8-character alphanumeric booking reference."""
    chars = string.ascii_uppercase + string.digits
    return "FH-" + "".join(random.choices(chars, k=6))


def _booking_to_out(booking: Booking, flight: Flight) -> BookingOut:
    return BookingOut(
        reference=booking.reference,
        flight_id=flight.id,
        flight_origin=flight.origin,
        flight_destination=flight.destination,
        flight_departure=flight.departure_datetime,
        passenger_name=booking.passenger_name,
        passport_number=booking.passport_number,
        seat_number=booking.seat_number,
        status=booking.status.value,  # ← Add .value here
        created_at=booking.created_at,
    )


@router.post("", response_model=BookingOut, status_code=201)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    """
    Book a seat on a flight.

    Overbooking policy: Bookings are denied when available_seats == 0.
    The last seat can be booked — but once it reaches 0, no further bookings
    are accepted. No waitlist is implemented (documented in ARCHITECTURE.md).
    """
    flight = db.query(Flight).filter(Flight.id == payload.flight_id.upper()).first()
    if not flight:
        raise HTTPException(status_code=404, detail=f"Flight {payload.flight_id} not found.")

    if flight.available_seats <= 0:
        raise HTTPException(
            status_code=409,
            detail="Sorry, this flight is fully booked. No seats available."
        )

    # Check if seat is already taken on this flight
    existing_seat = db.query(Booking).filter(
        Booking.flight_id == flight.id,
        Booking.seat_number == payload.seat_number,
        Booking.status == BookingStatus.CONFIRMED,
    ).first()
    if existing_seat:
        raise HTTPException(
            status_code=409,
            detail=f"Seat {payload.seat_number} is already taken on this flight. Please choose another."
        )

    # Check duplicate passport on same flight
    existing_passport = db.query(Booking).filter(
        Booking.flight_id == flight.id,
        Booking.passport_number == payload.passport_number.upper(),
        Booking.status == BookingStatus.CONFIRMED,
    ).first()
    if existing_passport:
        raise HTTPException(
            status_code=409,
            detail="A booking already exists for this passport number on this flight."
        )

    # Generate unique reference
    ref = _generate_reference()
    while db.query(Booking).filter(Booking.reference == ref).first():
        ref = _generate_reference()

    booking = Booking(
        reference=ref,
        flight_id=flight.id,
        passenger_name=payload.passenger_name,
        passport_number=payload.passport_number.upper(),
        seat_number=payload.seat_number.upper(),
        status=BookingStatus.CONFIRMED,
        created_at=datetime.utcnow(),
    )
    flight.available_seats -= 1

    db.add(booking)
    db.commit()
    db.refresh(booking)
    db.refresh(flight)

    return _booking_to_out(booking, flight)


@router.get("", response_model=List[BookingOut])
def get_bookings(
    passenger_name: Optional[str] = Query(None, min_length=2),
    reference: Optional[str] = Query(None, min_length=3),
    db: Session = Depends(get_db),
):
    """Retrieve bookings by passenger name or booking reference."""
    if not passenger_name and not reference:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one search parameter: passenger_name or reference."
        )

    query = db.query(Booking)
    if reference:
        query = query.filter(Booking.reference.ilike(f"%{reference.strip()}%"))
    if passenger_name:
        query = query.filter(Booking.passenger_name.ilike(f"%{passenger_name.strip()}%"))

    bookings = query.all()
    if not bookings:
        raise HTTPException(status_code=404, detail="No bookings found.")

    results = []
    for b in bookings:
        flight = db.query(Flight).filter(Flight.id == b.flight_id).first()
        results.append(_booking_to_out(b, flight))
    return results


@router.delete("/{reference}", response_model=dict)
def cancel_booking(reference: str, db: Session = Depends(get_db)):
    """Cancel a booking by reference. Restores seat availability on the flight."""
    booking = db.query(Booking).filter(
        Booking.reference == reference.upper()
    ).first()

    if not booking:
        raise HTTPException(status_code=404, detail=f"Booking {reference} not found.")

    if booking.status == BookingStatus.CANCELLED:
        raise HTTPException(status_code=409, detail="This booking is already cancelled.")

    flight = db.query(Flight).filter(Flight.id == booking.flight_id).first()

    booking.status = BookingStatus.CANCELLED
    if flight:
        flight.available_seats = min(flight.available_seats + 1, flight.total_seats)

    db.commit()

    return {
        "message": f"Booking {reference} has been successfully cancelled.",
        "reference": reference.upper(),
        "status": "CANCELLED",
    }