from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import uvicorn

from database import init_db
from routers import flights, bookings

app = FastAPI(title="FlightHub API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(flights.router, prefix="/flights", tags=["flights"])
app.include_router(bookings.router, prefix="/bookings", tags=["bookings"])

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def root():
    return {"message": "FlightHub API is running", "docs": "/docs"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)