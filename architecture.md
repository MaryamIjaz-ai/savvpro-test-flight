# FlightHub — Architecture & Design Decisions

## Data Model

### `flights` table

| Column | Type | Notes |
|---|---|---|
| `id` | String (PK) | e.g. `FH001` — manual for demo; UUID in production |
| `origin` | String | City name |
| `destination` | String | City name |
| `departure_datetime` | DateTime | UTC |
| `duration_minutes` | Integer | Flight duration |
| `price_per_seat` | Float | PKR |
| `total_seats` | Integer | Immutable capacity |
| `available_seats` | Integer | Decremented on booking, incremented on cancellation |

### `bookings` table

| Column | Type | Notes |
|---|---|---|
| `reference` | String (PK) | Format: `FH-XXXXXX` (random alphanumeric) |
| `flight_id` | String (FK → flights) | |
| `passenger_name` | String | Title-cased at write time |
| `passport_number` | String | Uppercased at write time |
| `seat_number` | String | e.g. `12A` |
| `status` | Enum | `CONFIRMED` or `CANCELLED` |
| `created_at` | DateTime | UTC timestamp |

---

## API Design

### Flights
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/flights` | List all flights |
| `GET` | `/flights/search?origin=&destination=&departure_date=` | Filter flights |
| `GET` | `/flights/{id}` | Get a single flight |

### Bookings
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/bookings` | Create a booking |
| `GET` | `/bookings?passenger_name=&reference=` | Retrieve bookings |
| `DELETE` | `/bookings/{reference}` | Cancel a booking |

All endpoints return appropriate HTTP status codes:
- `200 OK` — successful retrieval
- `201 Created` — booking created
- `400 Bad Request` — missing required query params
- `404 Not Found` — resource not found
- `409 Conflict` — business rule violation (overbooked, duplicate seat, etc.)
- `422 Unprocessable Entity` — validation error (FastAPI/Pydantic)

---

## Ambiguity Resolutions

### 1. Overbooking Policy

**Decision: Hard block — no overbooking, no waitlist.**

When `available_seats == 0`, any new booking attempt returns HTTP `409 Conflict` with the message: _"Sorry, this flight is fully booked. No seats available."_

**Reasoning:**  
For a travel agency internal tool, overselling creates liability. A simple hard block is safe, predictable, and easy to communicate to customers. A waitlist system would require asynchronous notifications (email/SMS) which is outside the scope of this tool. Staff are expected to check alternative flights manually.

The last available seat CAN be booked — the block only activates once `available_seats` hits exactly 0.

### 2. "Display relevant flight information" — UI Layout

**Decision: Prioritise route, time, price, and seat availability at a glance.**

Each flight card shows:
- **Origin → Destination** (large airport-style display)
- **Departure time** and date
- **Duration** (human-readable: e.g. 2h 30m)
- **Price per seat** (prominent)
- **Seat availability** with traffic-light colour coding:
  - Green: many seats available
  - Orange/Yellow: 5 or fewer seats (creates urgency)
  - Red "Sold Out": 0 seats

**Reasoning:** Travel agency staff need to qualify options quickly. Price and availability are the two most important factors for staff recommending options to customers.

### 3. Booking Reference Format

Format chosen: `FH-` prefix + 6 random uppercase alphanumeric characters (e.g. `FH-A3K9PZ`).

**Reasoning:**  
- The `FH-` prefix makes references immediately identifiable as FlightHub references.
- 6 random characters from 36 possibilities = 36^6 ≈ 2.1 billion combinations — negligible collision risk for a small agency tool.
- Uniqueness is also enforced in code (retry on collision).

### 4. Seat Validation

Format: numeric row (1–99) + letter (A–F). Example: `1A`, `12C`, `33F`.

**Reasoning:** Standard aircraft cabin layout. Rows beyond 99 are unusual for commercial aircraft. Letters G+ indicate premium/business class configurations not applicable to this demo.

### 5. Cancelled Booking Behaviour

Cancelled bookings are **soft-deleted** (status set to `CANCELLED`). The record is retained for audit purposes. Seat availability is restored immediately on cancellation.

---

## Technology Choices

| Component | Technology | Reason |
|---|---|---|
| Backend framework | FastAPI | Auto-generates OpenAPI docs, excellent Pydantic integration, async-ready |
| ORM | SQLAlchemy 2.x | Industry standard, SQLite-compatible |
| Database | SQLite | Zero configuration, file-based, sufficient for internal tool |
| Frontend server | Express.js | Lightweight, simple static file serving + proxy |
| Frontend UI | Vanilla HTML/CSS/JS | No build step required; easy to run |
| Testing | pytest + HTTPX | FastAPI's recommended testing stack |