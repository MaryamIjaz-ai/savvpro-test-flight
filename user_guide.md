# FlightHub — User Guide

## Web UI (Recommended)

Open **http://localhost:3000** in your browser.

### Tab 1 — Search Flights

1. Enter **From** (origin city), **To** (destination), and/or **Date**
2. Click **Search** — matching flights appear as cards
3. Click **Show All** to reset and see every available flight
4. Each card shows: route, departure time, duration, price, and seat availability
   - 🟢 Green count = plenty of seats
   - ⚡ Yellow = 5 or fewer seats left (book fast!)
   - 🔴 Sold Out = no seats available
5. Click **Book Now** to open the booking modal

### Booking a Flight (Modal)

Fill in:
- **Full Name** — must include first and last name (e.g. `Fatima Shah`)
- **Passport Number** — alphanumeric, e.g. `AB1234567`
- **Seat Number** — format: row number + letter A–F, e.g. `12A`, `33C`

Click **Confirm Booking** — your **booking reference** is shown in a green banner. **Save it.**

### Tab 2 — My Bookings

Search by **Passenger Name** or **Booking Reference** (or both).  
Each result shows: reference, route, date, seat, passenger info, and status.  
You can also cancel directly from here using the **Cancel** button on any confirmed booking.

### Tab 3 — Cancel

1. Enter your **Booking Reference** (e.g. `FH-A3K9PZ`)
2. Click **Look Up Booking** to see booking details
3. Click **Cancel This Booking** → confirm in the dialog
4. The booking status changes to `CANCELLED` and the seat is released

---

## API (curl examples)

### List All Flights
```bash
curl http://localhost:8001/flights
```

### Search Flights
```bash
curl "http://localhost:8001/flights/search?origin=Karachi&destination=Dubai"
curl "http://localhost:8001/flights/search?departure_date=2025-06-15"
```

### Get a Single Flight
```bash
curl http://localhost:8001/flights/FH001
```

### Book a Flight
```bash
curl -X POST http://localhost:8001/bookings -H "Content-Type: application/json" -d "{\"flight_id\":\"FH001\",\"passenger_name\":\"Ahmed Khan\",\"passport_number\":\"AB1234567\",\"seat_number\":\"12A\"}"
```

**Response:**
```json
{
  "reference": "FH-A3K9PZ",
  "flight_id": "FH001",
  "flight_origin": "Karachi",
  "flight_destination": "Lahore",
  "flight_departure": "2025-06-12T06:00:00",
  "passenger_name": "Ahmed Khan",
  "passport_number": "AB1234567",
  "seat_number": "12A",
  "status": "CONFIRMED",
  "created_at": "2025-06-11T10:23:45"
}
```

### View Bookings by Name
```bash
curl "http://localhost:8001/bookings?passenger_name=Ahmed%20Khan"
```

### View Booking by Reference
```bash
curl "http://localhost:8001/bookings?reference=FH-A3K9PZ"
```

### Cancel a Booking
```bash
curl -X DELETE http://localhost:8001/bookings/FH-A3K9PZ
```

**Response:**
```json
{
  "message": "Booking FH-A3K9PZ has been successfully cancelled.",
  "reference": "FH-A3K9PZ",
  "status": "CANCELLED"
}
```

---

## Error Responses

| HTTP Code | Meaning | Example |
|---|---|---|
| `404` | Not found | Flight or booking does not exist |
| `409` | Conflict | Flight is full, seat already taken, or double cancellation |
| `422` | Validation error | Invalid name format, bad seat number |
| `400` | Bad request | Missing required query parameters |

### Example: Fully Booked Flight
```json
{
  "detail": "Sorry, this flight is fully booked. No seats available."
}
```

### Example: Invalid Seat
```json
{
  "detail": [{"msg": "Seat must be in format like 12A, 1C, 33F"}]
}
```

---

## API Documentation

FastAPI auto-generates interactive docs:
- **Swagger UI:** http://localhost:8001/docs
- **ReDoc:** http://localhost:8001/redoc