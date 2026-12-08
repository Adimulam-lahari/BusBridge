
-- 1. Bus stops
CREATE TABLE IF NOT EXISTS stops (
    stop_id TEXT PRIMARY KEY,
    stop_code TEXT,
    stop_name TEXT NOT NULL,
    stop_lat DOUBLE PRECISION NOT NULL,
    stop_lon DOUBLE PRECISION NOT NULL,
    zone_id TEXT,
    location_type INTEGER DEFAULT 0,
    parent_station TEXT,
    platform_code TEXT,

    CHECK (stop_lat BETWEEN -90 AND 90),
    CHECK (stop_lon BETWEEN -180 AND 180)
);


-- 2. Bus routes
CREATE TABLE IF NOT EXISTS routes (
    route_id TEXT PRIMARY KEY,
    agency_id TEXT,
    route_short_name TEXT NOT NULL,
    route_long_name TEXT,
    route_desc TEXT,
    route_type INTEGER NOT NULL
);


-- 3. Service calendars
CREATE TABLE IF NOT EXISTS calendar (
    service_id TEXT PRIMARY KEY,
    monday INTEGER NOT NULL CHECK (monday IN (0, 1)),
    tuesday INTEGER NOT NULL CHECK (tuesday IN (0, 1)),
    wednesday INTEGER NOT NULL CHECK (wednesday IN (0, 1)),
    thursday INTEGER NOT NULL CHECK (thursday IN (0, 1)),
    friday INTEGER NOT NULL CHECK (friday IN (0, 1)),
    saturday INTEGER NOT NULL CHECK (saturday IN (0, 1)),
    sunday INTEGER NOT NULL CHECK (sunday IN (0, 1)),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,

    CHECK (start_date <= end_date)
);


-- 4. Scheduled trips
CREATE TABLE IF NOT EXISTS trips (
    trip_id TEXT PRIMARY KEY,
    route_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    trip_headsign TEXT,
    direction_id INTEGER,
    shape_id TEXT,

    FOREIGN KEY (route_id)
        REFERENCES routes(route_id),

    FOREIGN KEY (service_id)
        REFERENCES calendar(service_id),

    CHECK (direction_id IN (0, 1))
);


-- 5. Stop times
CREATE TABLE IF NOT EXISTS stop_times (
    trip_id TEXT NOT NULL,
    stop_id TEXT NOT NULL,
    stop_sequence INTEGER NOT NULL,
    arrival_time TEXT NOT NULL,
    departure_time TEXT NOT NULL,
    pickup_type INTEGER DEFAULT 0,
    drop_off_type INTEGER DEFAULT 0,
    arrival_seconds INTEGER NOT NULL,
    departure_seconds INTEGER NOT NULL,

    PRIMARY KEY (trip_id, stop_sequence),

    FOREIGN KEY (trip_id)
        REFERENCES trips(trip_id),

    FOREIGN KEY (stop_id)
        REFERENCES stops(stop_id),

    CHECK (stop_sequence >= 0),
    CHECK (arrival_seconds >= 0),
    CHECK (departure_seconds >= arrival_seconds),
    CHECK (pickup_type IN (0, 1, 2, 3)),
    CHECK (drop_off_type IN (0, 1, 2, 3))
);
