
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = BASE_DIR / "data" / "raw" / "gtfs"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def clean_stops():

    df = pd.read_csv(
        RAW_DIR / "stops.txt",
        dtype=str,
        encoding="utf-8-sig"
    )

    original_count = len(df)

    # Select useful columns
    columns = [
        "stop_id",
        "stop_code",
        "stop_name",
        "stop_lat",
        "stop_lon",
        "zone_id",
        "location_type",
        "parent_station",
        "platform_code"
    ]

    df = df[columns].copy()

    # Remove unnecessary whitespace
    df["stop_name"] = df["stop_name"].str.strip()

    # Convert coordinates to numeric values
    df["stop_lat"] = pd.to_numeric(
        df["stop_lat"], errors="coerce"
    )

    df["stop_lon"] = pd.to_numeric(
        df["stop_lon"], errors="coerce"
    )

    # Missing location_type defaults to 0 in GTFS
    df["location_type"] = df["location_type"].fillna("0")

    # Remove identical duplicates
    df = df.drop_duplicates()

    # Validate required fields and coordinates
    valid = (
        df["stop_id"].notna()
        & df["stop_name"].notna()
        & df["stop_id"].str.strip().ne("")
        & df["stop_name"].ne("")
        & df["stop_lat"].between(-90, 90)
        & df["stop_lon"].between(-180, 180)
    )

    rejected = df[~valid]
    df = df[valid].copy()

    # Validate primary key
    if df["stop_id"].duplicated().any():
        raise ValueError("Duplicate stop IDs found!")

    # Save processed data
    df.to_csv(
        PROCESSED_DIR / "stops.csv",
        index=False,
        encoding="utf-8"
    )

    rejected.to_csv(
        PROCESSED_DIR / "rejected_stops.csv",
        index=False,
        encoding="utf-8"
    )

    print("\nSTOPS CLEANING REPORT")
    print("Original records:", original_count)
    print("Cleaned records:", len(df))
    print("Invalid records:", len(rejected))
    print("Total removed:", original_count - len(df))


def clean_routes():

    df = pd.read_csv(
        RAW_DIR / "routes.txt",
        dtype=str,
        encoding="utf-8-sig"
    )

    original_count = len(df)

    columns = [
        "route_id",
        "agency_id",
        "route_short_name",
        "route_long_name",
        "route_desc",
        "route_type"
    ]

    df = df[columns].copy()

    # Standardize route names
    df["route_short_name"] = (
        df["route_short_name"].str.strip()
    )

    df["route_long_name"] = (
        df["route_long_name"].str.strip()
    )

    # Remove identical duplicates
    df = df.drop_duplicates()

    # Validate required fields
    valid = (
        df["route_id"].notna()
        & df["route_id"].str.strip().ne("")
        & df["route_short_name"].notna()
        & df["route_short_name"].ne("")
    )

    rejected = df[~valid]
    df = df[valid].copy()

    # Validate primary key
    if df["route_id"].duplicated().any():
        raise ValueError("Duplicate route IDs found!")

    # Save processed data
    df.to_csv(
        PROCESSED_DIR / "routes.csv",
        index=False,
        encoding="utf-8"
    )

    rejected.to_csv(
        PROCESSED_DIR / "rejected_routes.csv",
        index=False,
        encoding="utf-8"
    )

    print("\nROUTES CLEANING REPORT")
    print("Original records:", original_count)
    print("Cleaned records:", len(df))
    print("Invalid records:", len(rejected))
    print("Total removed:", original_count - len(df))


def clean_calendar():

    df = pd.read_csv(
        RAW_DIR / "calendar.txt",
        dtype=str,
        encoding="utf-8-sig"
    )

    original_count = len(df)

    df = df.drop_duplicates()

    days = [
        "monday", "tuesday", "wednesday",
        "thursday", "friday", "saturday",
        "sunday"
    ]

    # Validate operating days
    valid_days = df[days].isin(["0", "1"]).all(axis=1)

    # Convert GTFS dates
    df["start_date"] = pd.to_datetime(
        df["start_date"],
        format="%Y%m%d",
        errors="coerce"
    )

    df["end_date"] = pd.to_datetime(
        df["end_date"],
        format="%Y%m%d",
        errors="coerce"
    )

    # Validate records
    valid = (
        df["service_id"].notna()
        & df["service_id"].str.strip().ne("")
        & valid_days
        & df["start_date"].notna()
        & df["end_date"].notna()
        & (df["start_date"] <= df["end_date"])
    )

    rejected = df[~valid]
    df = df[valid].copy()

    if df["service_id"].duplicated().any():
        raise ValueError("Duplicate service IDs found!")

    df[days] = df[days].astype(int)

    df.to_csv(
        PROCESSED_DIR / "calendar.csv",
        index=False,
        date_format="%Y-%m-%d"
    )

    rejected.to_csv(
        PROCESSED_DIR / "rejected_calendar.csv",
        index=False
    )

    print("\nCALENDAR CLEANING REPORT")
    print("Original records:", original_count)
    print("Cleaned records:", len(df))
    print("Invalid records:", len(rejected))
    print("Total removed:", original_count - len(df))

def clean_trips():

    df = pd.read_csv(
        RAW_DIR / "trips.txt",
        dtype=str,
        encoding="utf-8-sig"
    )

    original_count = len(df)

    columns = [
        "trip_id",
        "route_id",
        "service_id",
        "trip_headsign",
        "direction_id",
        "shape_id"
    ]

    df = df[columns].copy()

    df["trip_headsign"] = (
        df["trip_headsign"].str.strip()
    )

    df = df.drop_duplicates()

    # Load previously cleaned datasets
    routes = pd.read_csv(
        PROCESSED_DIR / "routes.csv",
        dtype=str
    )

    calendar = pd.read_csv(
        PROCESSED_DIR / "calendar.csv",
        dtype=str
    )

    # Validate foreign keys
    valid_routes = df["route_id"].isin(
        routes["route_id"]
    )

    valid_services = df["service_id"].isin(
        calendar["service_id"]
    )

    # Validate trip records
    valid = (
        df["trip_id"].notna()
        & df["trip_id"].str.strip().ne("")
        & valid_routes
        & valid_services
        & df["direction_id"].isin(["0", "1"])
    )

    rejected = df[~valid]
    df = df[valid].copy()

    if df["trip_id"].duplicated().any():
        raise ValueError("Duplicate trip IDs found!")

    df["direction_id"] = df["direction_id"].astype(int)

    df.to_csv(
        PROCESSED_DIR / "trips.csv",
        index=False,
        encoding="utf-8"
    )

    rejected.to_csv(
        PROCESSED_DIR / "rejected_trips.csv",
        index=False,
        encoding="utf-8"
    )

    print("\nTRIPS CLEANING REPORT")
    print("Original records:", original_count)
    print("Cleaned records:", len(df))
    print("Invalid records:", len(rejected))
    print("Total removed:", original_count - len(df))
    print("Invalid route references:", (~valid_routes).sum())
    print("Invalid service references:", (~valid_services).sum())


def gtfs_time_to_seconds(series):

    parts = series.str.extract(
        r"^(\d+):([0-5]\d):([0-5]\d)$"
    )

    hours = pd.to_numeric(parts[0], errors="coerce")
    minutes = pd.to_numeric(parts[1], errors="coerce")
    seconds = pd.to_numeric(parts[2], errors="coerce")

    return (
        hours * 3600
        + minutes * 60
        + seconds
    ).astype("Int64")

def clean_stop_times():

    print("\nStarting stop times transformation...")

    stops = pd.read_csv(
        PROCESSED_DIR / "stops.csv",
        dtype=str
    )

    trips = pd.read_csv(
        PROCESSED_DIR / "trips.csv",
        dtype=str
    )

    valid_stop_ids = set(stops["stop_id"])
    valid_trip_ids = set(trips["trip_id"])

    output_path = PROCESSED_DIR / "stop_times.csv"
    rejected_path = PROCESSED_DIR / "rejected_stop_times.csv"

    # Remove previous output before rerunning
    output_path.unlink(missing_ok=True)
    rejected_path.unlink(missing_ok=True)

    columns = [
        "trip_id",
        "stop_id",
        "stop_sequence",
        "arrival_time",
        "departure_time",
        "pickup_type",
        "drop_off_type"
    ]

    total_records = 0
    total_cleaned = 0
    total_rejected = 0
    total_duplicates = 0

    chunks = pd.read_csv(
        RAW_DIR / "stop_times.txt",
        dtype=str,
        encoding="utf-8-sig",
        chunksize=100000
    )

    for chunk_number, df in enumerate(chunks, start=1):

        total_records += len(df)

        # Optional GTFS fields default to zero
        for column in ["pickup_type", "drop_off_type"]:
            if column not in df.columns:
                df[column] = "0"

            df[column] = df[column].fillna("0")

        df = df[columns].copy()

        # Remove identical duplicates within the chunk
        before = len(df)
        df = df.drop_duplicates()
        total_duplicates += before - len(df)

        # Convert stop sequence to numeric
        df["stop_sequence"] = pd.to_numeric(
            df["stop_sequence"],
            errors="coerce"
        )

        # Convert arrival and departure times
        df["arrival_seconds"] = gtfs_time_to_seconds(
            df["arrival_time"]
        )

        df["departure_seconds"] = gtfs_time_to_seconds(
            df["departure_time"]
        )

        # Validate foreign keys
        valid_stops = df["stop_id"].isin(valid_stop_ids)
        valid_trips = df["trip_id"].isin(valid_trip_ids)

        # Validate stop-time records
        valid = (
            valid_stops
            & valid_trips
            & df["stop_sequence"].notna()
            & (df["stop_sequence"] >= 0)
            & (df["stop_sequence"] % 1 == 0)
            & df["arrival_seconds"].notna()
            & df["departure_seconds"].notna()
            & (
                df["departure_seconds"]
                >= df["arrival_seconds"]
            )
            & df["pickup_type"].isin(["0", "1", "2", "3"])
            & df["drop_off_type"].isin(["0", "1", "2", "3"])
        ).fillna(False)

        rejected = df[~valid].copy()
        cleaned = df[valid].copy()

        cleaned["stop_sequence"] = (
            cleaned["stop_sequence"].astype(int)
        )

        total_cleaned += len(cleaned)
        total_rejected += len(rejected)

        # Append cleaned records
        cleaned.to_csv(
            output_path,
            mode="a",
            header=not output_path.exists(),
            index=False,
            encoding="utf-8"
        )

        # Append rejected records
        rejected.to_csv(
            rejected_path,
            mode="a",
            header=not rejected_path.exists(),
            index=False,
            encoding="utf-8"
        )

        print(
            f"Chunk {chunk_number}: "
            f"Processed={len(df)}, "
            f"Cleaned={len(cleaned)}, "
            f"Rejected={len(rejected)}"
        )

    print("\nSTOP TIMES CLEANING REPORT")
    print("Original records:", total_records)
    print("Cleaned records:", total_cleaned)
    print("Invalid records:", total_rejected)
    print("Duplicate rows removed:", total_duplicates)
    print("Total removed:", total_records - total_cleaned)

if __name__ == "__main__":

    print("Starting data transformation...")

    clean_stops()
    clean_routes()
    clean_calendar()
    clean_trips()
    clean_stop_times()

    print("\nData transformation completed!")