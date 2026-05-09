# ✈ FlightHub — Flight Search & Booking System

A minimal full-stack flight booking tool for travel agency staff.  
**Backend:** Python + FastAPI · **Frontend:** Node.js + Express · **Database:** SQLite

---

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- pip & npm

---

### 1. Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

The API will be available at **http://localhost:8001**  
Interactive API docs: **http://localhost:8001/docs**

The SQLite database (`flighthub.db`) is created automatically on first run with 8 sample flights seeded.

---

### 2. Frontend Setup

```bash
cd frontend
npm install
npm start
```

The UI will be available at **http://localhost:3000**

> The frontend proxies all `/api/*` requests to the backend at `http://localhost:8001`.  
> Both servers must be running simultaneously.

---

### 3. Run Tests

```bash
cd backend
pytest ../tests/test_api.py -v
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `3000` | Frontend server port |
| `API_URL` | `http://localhost:8001` | Backend URL for proxy |

---

## Project Structure

```
flighthub/
├── backend/
│   ├── main.py           # FastAPI app entry point
│   ├── database.py       # SQLAlchemy models + DB init + seeding
│   ├── schemas.py        # Pydantic request/response schemas
│   ├── routers/
│   │   ├── flights.py    # Flight endpoints
│   │   └── bookings.py   # Booking endpoints
│   └── requirements.txt
├── frontend/
│   ├── server.js         # Express server + proxy
│   ├── package.json
│   └── public/
│       └── index.html    # Single-page frontend app
├── tests/
│   └── test_api.py       # pytest test suite (25+ tests)
├── README.md
├── ARCHITECTURE.md
├── AI_USAGE.md
├── USER_GUIDE.md
└── .gitignore
```

---

## Assumptions

1. All times are stored and returned in **UTC**. The UI displays them as-is.
2. Seat numbers follow the format `{row}{letter}` e.g. `12A`, `1F`. Valid letters: A–F.
3. No authentication or user login — this is an internal agency tool.
4. Prices are in **PKR (Pakistani Rupees)** based on the travel agency context.
5. The backend must start before the frontend for the proxy to function.