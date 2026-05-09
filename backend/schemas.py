from pydantic import BaseModel, validator, Field
from typing import Optional
from datetime import datetime


class FlightOut(BaseModel):
    id: str
    origin: str
    destination: str
    departure_datetime: datetime
    duration_minutes: int
    price_per_seat: float
    total_seats: int
    available_seats: int

    class Config:
        from_attributes = True

    @property
    def duration_display(self) -> str:
        h, m = divmod(self.duration_minutes, 60)
        return f"{h}h {m}m" if m else f"{h}h"


class BookingCreate(BaseModel):
    flight_id: str = Field(..., min_length=1)
    passenger_name: str = Field(..., min_length=2, max_length=100)
    passport_number: str = Field(..., min_length=5, max_length=20)
    seat_number: str = Field(..., min_length=2, max_length=5)

    @validator("passenger_name")
    def name_must_have_space(cls, v):
        if len(v.split()) < 2:
            raise ValueError("Please provide full name (first and last name)")
        return v.strip().title()

    @validator("passport_number")
    def passport_alphanumeric(cls, v):
        if not v.strip().isalnum():
            raise ValueError("Passport number must be alphanumeric")
        return v.strip().upper()

    @validator("seat_number")
    def seat_format(cls, v):
        v = v.strip().upper()
        if not v[:-1].isdigit() or v[-1] not in "ABCDEF":
            raise ValueError("Seat must be in format like 12A, 1C, 33F")
        return v


class BookingOut(BaseModel):
    reference: str
    flight_id: str
    flight_origin: str
    flight_destination: str
    flight_departure: datetime
    passenger_name: str
    passport_number: str
    seat_number: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True