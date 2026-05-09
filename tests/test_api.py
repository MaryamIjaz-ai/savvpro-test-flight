"""
FlightHub Backend Tests
Tests cover: flight listing, flight search, booking creation (business rules), 
overbooking prevention, cancellation, and seat restoration.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta

# Use in-memory SQLite for tests
TEST_DB_URL = "sqlite:///./test_flighthub.db"

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Base, Flight, Booking, BookingStatus, get_db
from main import app

# Setup test DB
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    """Create all tables and seed test data before each test."""
    Base.metadata.create_all(bind=engine)
    db = TestSessionLocal()

    now = datetime.utcnow()
    # Flight with plenty of seats
    db.add(Flight(id="T001", origin="Karachi", destination="Lahore",
                  departure_datetime=now + timedelta(days=2),
                  duration_minutes=90, price_per_seat=8000.0,
                  total_seats=50, available_seats=10))
    # Flight with only 1 seat
    db.add(Flight(id="T002", origin="Lahore", destination="Dubai",
                  departure_datetime=now + timedelta(days=3),
                  duration_minutes=200, price_per_seat=22000.0,
                  total_seats=5, available_seats=1))
    # Fully booked flight
    db.add(Flight(id="T003", origin="Islamabad", destination="London",
                  departure_datetime=now + timedelta(days=4),
                  duration_minutes=480, price_per_seat=90000.0,
                  total_seats=100, available_seats=0))
    db.commit()
    db.close()

    yield

    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


# ─── FLIGHT LISTING TESTS ────────────────────────────────────────────────────

class TestFlightListing:
    def test_list_all_flights_returns_200(self):
        """GET /flights should return 200 with a list."""
        res = client.get("/flights")
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) >= 3

    def test_flight_contains_required_fields(self):
        """Each flight must contain all required display fields."""
        res = client.get("/flights")
        flight = res.json()[0]
        required = {"id", "origin", "destination", "departure_datetime",
                    "duration_minutes", "price_per_seat", "total_seats", "available_seats"}
        assert required.issubset(flight.keys())

    def test_get_single_flight(self):
        """GET /flights/{id} should return that specific flight."""
        res = client.get("/flights/T001")
        assert res.status_code == 200
        assert res.json()["id"] == "T001"
        assert res.json()["origin"] == "Karachi"

    def test_get_nonexistent_flight_returns_404(self):
        """GET /flights/NOPE should return 404."""
        res = client.get("/flights/NOPE")
        assert res.status_code == 404


# ─── FLIGHT SEARCH TESTS ─────────────────────────────────────────────────────

class TestFlightSearch:
    def test_search_by_origin(self):
        res = client.get("/flights/search?origin=Karachi")
        assert res.status_code == 200
        for f in res.json():
            assert "karachi" in f["origin"].lower()

    def test_search_by_destination(self):
        res = client.get("/flights/search?destination=Dubai")
        assert res.status_code == 200
        for f in res.json():
            assert "dubai" in f["destination"].lower()

    def test_search_no_results_returns_404(self):
        res = client.get("/flights/search?origin=Timbuktu")
        assert res.status_code == 404
        assert "No flights found" in res.json()["detail"]

    def test_search_case_insensitive(self):
        res = client.get("/flights/search?origin=karachi")
        assert res.status_code == 200

    def test_search_partial_match(self):
        res = client.get("/flights/search?destination=dub")
        assert res.status_code == 200


# ─── BOOKING TESTS (BUSINESS RULES) ──────────────────────────────────────────

class TestBookingCreation:
    def test_successful_booking(self):
        """A valid booking should return 201 with a reference."""
        payload = {
            "flight_id": "T001",
            "passenger_name": "Ahmed Khan",
            "passport_number": "AB1234567",
            "seat_number": "12A"
        }
        res = client.post("/bookings", json=payload)
        assert res.status_code == 201
        data = res.json()
        assert data["reference"].startswith("FH-")
        assert data["passenger_name"] == "Ahmed Khan"
        assert data["status"] == "CONFIRMED"
        assert data["seat_number"] == "12A"

    def test_booking_reference_is_unique(self):
        """Two bookings should get different references."""
        payload1 = {"flight_id": "T001", "passenger_name": "Ali Raza", "passport_number": "AA1111111", "seat_number": "1A"}
        payload2 = {"flight_id": "T001", "passenger_name": "Sara Ahmed", "passport_number": "BB2222222", "seat_number": "2B"}
        r1 = client.post("/bookings", json=payload1)
        r2 = client.post("/bookings", json=payload2)
        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["reference"] != r2.json()["reference"]

    def test_reduces_available_seats(self):
        """Booking should decrement available_seats by 1."""
        before = client.get("/flights/T001").json()["available_seats"]
        client.post("/bookings", json={
            "flight_id": "T001", "passenger_name": "Test User",
            "passport_number": "TU9999999", "seat_number": "5F"
        })
        after = client.get("/flights/T001").json()["available_seats"]
        assert after == before - 1

    # ── OVERBOOKING RULE ─────────────────────────────────────────────────────

    def test_overbooking_prevention(self):
        """
        BUSINESS RULE: When available_seats == 0, booking must be rejected (409).
        FlightHub policy: Hard block — no waitlist, no overbooking.
        """
        # T003 is seeded with 0 seats
        res = client.post("/bookings", json={
            "flight_id": "T003",
            "passenger_name": "John Doe",
            "passport_number": "XY9876543",
            "seat_number": "1A"
        })
        assert res.status_code == 409
        assert "fully booked" in res.json()["detail"].lower()

    def test_last_seat_can_be_booked(self):
        """The last available seat (available_seats==1) CAN be booked."""
        res = client.post("/bookings", json={
            "flight_id": "T002",
            "passenger_name": "Fatima Shah",
            "passport_number": "FS1234567",
            "seat_number": "3C"
        })
        assert res.status_code == 201
        # Now flight is full
        after = client.get("/flights/T002").json()["available_seats"]
        assert after == 0

    def test_duplicate_seat_rejected(self):
        """Two passengers cannot book the same seat on the same flight."""
        payload = {"flight_id": "T001", "passenger_name": "First Person", "passport_number": "FP1111111", "seat_number": "7D"}
        client.post("/bookings", json=payload)
        res2 = client.post("/bookings", json={
            "flight_id": "T001", "passenger_name": "Second Person",
            "passport_number": "SP2222222", "seat_number": "7D"
        })
        assert res2.status_code == 409
        assert "already taken" in res2.json()["detail"].lower()

    def test_duplicate_passport_same_flight_rejected(self):
        """One passport cannot appear twice on the same flight."""
        client.post("/bookings", json={"flight_id": "T001", "passenger_name": "Maria Ali", "passport_number": "PASSPORT1", "seat_number": "8A"})
        res2 = client.post("/bookings", json={"flight_id": "T001", "passenger_name": "Maria Ali", "passport_number": "PASSPORT1", "seat_number": "9B"})
        assert res2.status_code == 409

    # ── VALIDATION ───────────────────────────────────────────────────────────

    def test_single_word_name_rejected(self):
        """Name without a space (no last name) must be rejected."""
        res = client.post("/bookings", json={
            "flight_id": "T001", "passenger_name": "Ahmed",
            "passport_number": "AB1234567", "seat_number": "10A"
        })
        assert res.status_code == 422

    def test_invalid_seat_format_rejected(self):
        """Seat like '12Z' or 'abc' must be rejected."""
        res = client.post("/bookings", json={
            "flight_id": "T001", "passenger_name": "Valid Name",
            "passport_number": "VP1234567", "seat_number": "12Z"
        })
        assert res.status_code == 422

    def test_nonexistent_flight_booking_returns_404(self):
        res = client.post("/bookings", json={
            "flight_id": "GHOST", "passenger_name": "Ghost Rider",
            "passport_number": "GR1234567", "seat_number": "1A"
        })
        assert res.status_code == 404


# ─── VIEW BOOKINGS TESTS ──────────────────────────────────────────────────────

class TestViewBookings:
    def _make_booking(self, flight="T001", name="Zara Malik", passport="ZM9876543", seat="14B"):
        return client.post("/bookings", json={
            "flight_id": flight, "passenger_name": name,
            "passport_number": passport, "seat_number": seat
        })

    def test_find_booking_by_passenger_name(self):
        self._make_booking(name="Yasir Qureshi")
        res = client.get("/bookings?passenger_name=Yasir Qureshi")
        assert res.status_code == 200
        assert any("Yasir Qureshi" in b["passenger_name"] for b in res.json())

    def test_find_booking_by_reference(self):
        r = self._make_booking()
        ref = r.json()["reference"]
        res = client.get(f"/bookings?reference={ref}")
        assert res.status_code == 200
        assert res.json()[0]["reference"] == ref

    def test_no_params_returns_400(self):
        res = client.get("/bookings")
        assert res.status_code == 400

    def test_unknown_name_returns_404(self):
        res = client.get("/bookings?passenger_name=Nobody Ever")
        assert res.status_code == 404


# ─── CANCELLATION TESTS ───────────────────────────────────────────────────────

class TestCancellation:
    def _book(self):
        r = client.post("/bookings", json={
            "flight_id": "T001", "passenger_name": "Cancel Test",
            "passport_number": "CT1234567", "seat_number": "20A"
        })
        assert r.status_code == 201
        return r.json()["reference"]

    def test_successful_cancellation(self):
        """BUSINESS RULE: Cancellation updates status to CANCELLED."""
        ref = self._book()
        res = client.delete(f"/bookings/{ref}")
        assert res.status_code == 200
        assert res.json()["status"] == "CANCELLED"

    def test_cancellation_restores_seat(self):
        """BUSINESS RULE: Cancellation must restore available_seats by 1."""
        before = client.get("/flights/T001").json()["available_seats"]
        ref = self._book()
        after_book = client.get("/flights/T001").json()["available_seats"]
        assert after_book == before - 1

        client.delete(f"/bookings/{ref}")
        after_cancel = client.get("/flights/T001").json()["available_seats"]
        assert after_cancel == before  # restored

    def test_double_cancellation_rejected(self):
        """Cancelling an already-cancelled booking must return 409."""
        ref = self._book()
        client.delete(f"/bookings/{ref}")
        res = client.delete(f"/bookings/{ref}")
        assert res.status_code == 409

    def test_cancel_nonexistent_returns_404(self):
        res = client.delete("/bookings/FH-FAKREF")
        assert res.status_code == 404