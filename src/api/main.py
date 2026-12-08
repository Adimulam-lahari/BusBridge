
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from src.db_connection import engine

from src.routing.raptor.network_manager import (
    NetworkManager
)

from src.routing.raptor.target_pruned_engine import (
    TargetPrunedEngine
)


app = FastAPI(
    title="BusBridge API",
    description="Bengaluru BMTC Bus Journey Planner",
    version="1.0.0"
)


network_manager = NetworkManager()


@app.get("/")
def home():

    return {
        "application": "BusBridge",
        "message": "Welcome to BusBridge API",
        "version": "1.0.0",
        "dashboard": "/dashboard/"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "BusBridge API"
    }


@app.get("/api/stops")
def search_stops(
    search: str = Query(..., min_length=2),
    limit: int = Query(20, ge=1, le=100)
):

    query = text("""
        SELECT
            stop_id,
            stop_name
        FROM public.stops
        WHERE stop_name ILIKE :search
        ORDER BY stop_name, stop_id
        LIMIT :limit
    """)

    try:

        with engine.connect() as connection:

            result = connection.execute(
                query,
                {
                    "search": f"%{search.strip()}%",
                    "limit": limit
                }
            )

            stops = [
                dict(row)
                for row in result.mappings()
            ]

        return {
            "search": search,
            "count": len(stops),
            "stops": stops
        }

    except Exception as error:

        print("Stop search error:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to search bus stops."
        )


@app.get("/api/journeys")
def search_journeys(
    source: str = Query(..., min_length=2),
    destination: str = Query(..., min_length=2),
    travel_date: date = Query(...),
    departure_time: str = Query(...),
    max_transfers: int = Query(2, ge=0, le=2)
):

    source = source.strip()
    destination = destination.strip()

    if not source or not destination:

        raise HTTPException(
            status_code=400,
            detail="Source and destination are required."
        )

    if source.casefold() == destination.casefold():

        raise HTTPException(
            status_code=400,
            detail="Source and destination must be different."
        )

    try:

        datetime.strptime(
            departure_time,
            "%H:%M"
        )

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Departure time must be in HH:MM format."
        )

    try:

        network = network_manager.get_network(
            travel_date.isoformat()
        )

        routing_engine = TargetPrunedEngine(
            network
        )

        result = routing_engine.find_journeys(
            source=source,
            destination=destination,
            departure_time=departure_time,
            max_transfers=max_transfers,
            transfer_buffer_minutes=5
        )

        journeys = result["journeys"]

        return {
            "source": source,
            "destination": destination,
            "travel_date": travel_date.isoformat(),
            "requested_departure": departure_time,
            "max_transfers": max_transfers,
            "database_revision": network.database_revision,
            "journey_count": len(journeys),
            "search_time_seconds": result["search_time"],
            "journeys": journeys
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print("Journey search error:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to find bus journeys."
        )


# Serve frontend files

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DASHBOARD_DIRECTORY = PROJECT_ROOT / "dashboard"

app.mount(
    "/dashboard",
    StaticFiles(
        directory=str(DASHBOARD_DIRECTORY),
        html=True
    ),
    name="dashboard"
)
