# 🚌 BusBridge

A smart public transport journey planner for Bengaluru, built using real BMTC GTFS data.

BusBridge helps commuters discover bus journeys, identify transfer locations, and plan their travel using scheduled public transport data.

## Features

- Bus stop search and autocomplete
- Direct bus journey planning
- Multiple-transfer journey planning
- Travel date and departure time selection
- Bus numbers and scheduled timings
- Boarding and destination stop information
- Transfer waiting time calculation
- Earliest-arrival journey recommendations
- Responsive web interface

## Technology Stack

| Component            | Technology                             |
| -------------------- | -------------------------------------- |
| Programming Language | Python                                 |
| Database             | PostgreSQL                             |
| Backend              | FastAPI                                |
| Frontend             | HTML, CSS, JavaScript                  |
| Routing Algorithm    | RAPTOR-based routing                   |
| Data Source          | BMTC GTFS                              |
| Caching              | Compressed JSONL and in-memory caching |
| Version Control      | Git                                    |

## Architecture

    BMTC GTFS Dataset
           |
           v
    Data Extraction
           |
           v
    Data Transformation
           |
           v
    PostgreSQL Database
           |
           v
    Network Cache and Manager
           |
           v
    RAPTOR Routing Engine
           |
           v
    FastAPI Backend
           |
           v
    BusBridge Web Interface

## Dataset

BusBridge processes real Bengaluru public transport
schedule data.

| Dataset       |   Records |
| ------------- | --------: |
| Stops         |    10,165 |
| Routes        |     5,359 |
| Calendar      |        62 |
| Trips         |    76,675 |
| Stop Times    | 2,273,542 |
| Total Records | 2,365,803 |

Data source:
https://github.com/Vonter/bmtc-gtfs

## Routing Engine

The routing engine implements RAPTOR-based journey
planning with the following capabilities:

- Service-date filtering
- Route pattern identification
- Multiple-transfer routing
- Earliest-arrival optimization
- Pareto journey filtering
- Destination-based pruning
- Transfer buffer validation
- Overnight GTFS time handling

## Performance

Observed local development benchmarks:

| Operation                           | Execution Time      |
| ----------------------------------- | ------------------- |
| Direct journey search               | 0.126 seconds       |
| Single-transfer search              | 0.917 seconds       |
| Two-transfer search                 | 1.670 seconds       |
| Average in-memory network retrieval | 2.48 milliseconds   |
| Compressed daily network cache      | Approximately 20 MB |

These measurements are based on selected test scenarios
and may vary depending on hardware and journey parameters.

## API Endpoints

| Method | Endpoint      | Description             |
| ------ | ------------- | ----------------------- |
| GET    | /             | Application information |
| GET    | /health       | Application health      |
| GET    | /api/stops    | Search bus stops        |
| GET    | /api/journeys | Search bus journeys     |
| GET    | /dashboard/   | Web application         |

## Project Structure

    BusBridge/
    ├── dashboard/
    │   ├── index.html
    │   ├── style.css
    │   └── script.js
    ├── database/
    │   └── schema.sql
    ├── src/
    │   ├── api/
    │   ├── extract/
    │   ├── transform/
    │   ├── load/
    │   ├── routing/
    │   │   └── raptor/
    │   └── db_connection.py
    ├── requirements.txt
    ├── .gitignore
    └── README.md

## Local Setup

Prerequisites:

- Python 3.11
- PostgreSQL
- Git

Create a Python virtual environment:

    python -m venv .venv

Activate the virtual environment on Windows:

    .\.venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements.txt

Create a PostgreSQL database named busbridge.

Configure the local database connection using a .env file.

Download and prepare the GTFS dataset:

    python -m src.extract.download_gtfs
    python -m src.transform.clean_data

Create database tables and load the dataset:

    python -m src.load.create_tables
    python -m src.load.load_data

The revision-tracking database objects must also be
initialized before using the revision-aware cache.

The current development cache directory is
D:\BusBridge\cache and may require configuration
for other environments.

## Running the Application

    python -m uvicorn src.api.main:app --reload

Web application:

http://127.0.0.1:8000/dashboard/

Swagger API documentation:

http://127.0.0.1:8000/docs

## Current Limitations

- Journey timings are based on scheduled GTFS data.
- Real-time bus tracking is not supported.
- Journey searches support up to two transfers.
- Walking connections are not currently supported.
- Stop selection is based on stop-name matching.

## Project Status

Version 1.0 - Functional local application.

## Author

Adimulam Lahari

Developed as a personal project to explore data
engineering, public transport routing, backend
development, and full-stack application integration.

## Application Screenshots

### Direct Bus Journey

Marathahalli to Silk Board

![Direct Journey](screenshots/direct-journey.png)

### Multiple-Transfer Journey

Marathahalli to MD Block

![Transfer Journey](screenshots/transfer-journey.png)
