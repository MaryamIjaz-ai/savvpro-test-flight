from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Enum, ForeignKey, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import enum

DATABASE_URL = "sqlite:///./flighthub.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class BookingStatus(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class Flight(Base):
    __tablename__ = "flights"

    id = Column(String, primary_key=True)
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    departure_datetime = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    price_per_seat = Column(Float, nullable=False)
    total_seats = Column(Integer, nullable=False)
    available_seats = Column(Integer, nullable=False)


class Booking(Base):
    __tablename__ = "bookings"

    reference = Column(String, primary_key=True)
    flight_id = Column(String, ForeignKey("flights.id"), nullable=False)
    passenger_name = Column(String, nullable=False)
    passport_number = Column(String, nullable=False)
    seat_number = Column(String, nullable=False)
    status = Column(Enum(BookingStatus), default=BookingStatus.CONFIRMED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    _seed_flights()


def _seed_flights():
    db = SessionLocal()
    try:
        count = db.execute(text("SELECT COUNT(*) FROM flights")).scalar()
        if count > 0:
            return

        now = datetime.utcnow()
        sample_flights = [
            Flight(id="FH001", origin="Karachi", destination="Lahore",
                   departure_datetime=now + timedelta(days=1, hours=6),
                   duration_minutes=90, price_per_seat=8500.0,
                   total_seats=120, available_seats=45),
            Flight(id="FH002", origin="Lahore", destination="Islamabad",
                   departure_datetime=now + timedelta(days=1, hours=9),
                   duration_minutes=55, price_per_seat=6200.0,
                   total_seats=80, available_seats=20),
            Flight(id="FH003", origin="Islamabad", destination="Karachi",
                   departure_datetime=now + timedelta(days=2, hours=14),
                   duration_minutes=120, price_per_seat=9000.0,
                   total_seats=150, available_seats=0),
            Flight(id="FH004", origin="Karachi", destination="Dubai",
                   departure_datetime=now + timedelta(days=3, hours=22),
                   duration_minutes=175, price_per_seat=25000.0,
                   total_seats=200, available_seats=85),
            Flight(id="FH005", origin="Lahore", destination="Dubai",
                   departure_datetime=now + timedelta(days=2, hours=8),
                   duration_minutes=190, price_per_seat=22000.0,
                   total_seats=180, available_seats=60),
            Flight(id="FH006", origin="Islamabad", destination="London",
                   departure_datetime=now + timedelta(days=5, hours=2),
                   duration_minutes=480, price_per_seat=85000.0,
                   total_seats=250, available_seats=120),
            Flight(id="FH007", origin="Karachi", destination="Islamabad",
                   departure_datetime=now + timedelta(days=1, hours=16),
                   duration_minutes=110, price_per_seat=7800.0,
                   total_seats=100, available_seats=3),
            Flight(id="FH008", origin="Dubai", destination="Karachi",
                   departure_datetime=now + timedelta(days=4, hours=11),
                   duration_minutes=165, price_per_seat=23000.0,
                   total_seats=200, available_seats=150),
        ]
        db.add_all(sample_flights)
        db.commit()
    finally:
        db.close()