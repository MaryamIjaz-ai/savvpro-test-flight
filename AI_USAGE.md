# AI Usage Log — FlightHub Assessment

## Tool Used
**Claude (Anthropic)** — claude.ai web interface (Claude Sonnet 4)

---

## How AI Was Used

The AI coding agent was used as the primary implementation driver. The workflow was:

1. **Architecture planning** — Described the requirements and asked Claude to propose a data model and API structure before writing any code.
2. **Code generation** — Provided Claude with the schema design and asked it to implement each component (database models, routers, schemas, frontend) iteratively.
3. **Test writing** — Asked Claude to write a comprehensive pytest suite covering business rules, validation, and edge cases.
---

## Key Prompts Used

### Prompt 1 — Architecture Design
> "I'm building FlightHub, a FastAPI + Express flight booking app. Design a SQLite data model with two tables: flights and bookings. Include fields for seat availability tracking and booking status. Explain your overbooking policy decision."

**What Claude got right:** The two-table design was clean and practical. It correctly identified `available_seats` as a mutable counter (separate from `total_seats`) and proposed the soft-delete pattern for cancellations.

---

### Prompt 2 — Backend Implementation
> "Implement the FastAPI backend with these routers: GET /flights, GET /flights/search (filter by origin, destination, date), POST /bookings with validation (full name, valid passport, seat format 12A), GET /bookings by name or reference, DELETE /bookings/{ref}. Use SQLAlchemy with SQLite. Include Pydantic validators."

**What Claude got right:** The router structure, dependency injection with `get_db`, Pydantic validators for name (must have space) and seat format (digit + A-F letter).

**What needed correction:** Initially Claude used `orm_mode = True` (Pydantic v1 style). Had to prompt it to use `from_attributes = True` for Pydantic v2 compatibility. Also the `BookingOut` schema initially returned raw flight_id without joining flight details — corrected by constructing the response manually in the router.

---

### Prompt 3 — Frontend
> "Build a single-page HTML/CSS/JS frontend served by Express. It should have three tabs: Search Flights (with origin/destination/date filters), My Bookings (search by name or reference), and Cancel (lookup by reference then confirm). Use a modern card-based design with colour-coded seat availability. All API calls go through /api proxy."

**What Claude got right:** The overall layout, the proxy configuration in Express, the modal for booking, and the traffic-light colouring for seats.

**What needed correction:** Claude initially used `form` tags with `action` attributes instead of event handlers — replaced with `onclick` handlers. Also the date input was producing ISO format that didn't match the FastAPI `date` query param — added explicit `.value` extraction.

---

### Prompt 4 — Tests
> "Write pytest tests for the FlightHub API using TestClient. Cover: flight listing, search (including no results), booking creation, overbooking prevention (business rule test), duplicate seat detection, cancellation, and seat restoration after cancellation. Use a separate in-memory SQLite DB and autouse fixture."

**What Claude got right:** The fixture pattern with `autouse=True`, the business rule tests for overbooking and seat restoration, and the structure of seeding specific flights (one with 0 seats, one with 1 seat, one with many seats).

**What needed correction:** Claude initially used `@pytest.fixture(scope="module")` which caused test isolation issues between test classes. Changed to default function scope with `drop_all` in teardown.

---

## What the AI Got Wrong (Summary)

1. Repository Setup
❌ Suggested creating new "flighthub" repo

✅ Should have said: Fork existing savvpro-test-flight repo

2. Port Conflict
❌ Didn't detect existing project on port 8000

✅ Should have suggested port 8001 immediately

3. Windows Command Syntax
❌ Used Unix backslash \ line continuation

✅ Should use single-line commands or PowerShell


4. Enum Serialization
❌ Returned booking.status (Enum object)

✅ Should return booking.status.value (string)

5. URL Spaces in CMD
❌ Didn't handle spaces in query parameters

✅ Should use %20 or remove spaces

6. Python Environment
❌ Ran pytest without activating virtual environment

✅ Should activate venv first or use python -m pytest

---

## Overall Assessment

Claude was effective for ~85% of the implementation. The gaps were mostly around version-specific API differences (Pydantic v1 vs v2) and subtle test isolation issues. All corrections were minor and identified through local testing.