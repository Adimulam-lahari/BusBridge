
from datetime import date, time
from time import perf_counter

from sqlalchemy import text
from src.db_connection import engine


def find_connecting_routes(
    source,
    destination,
    journey_date,
    departure_time,
    limit=20
):
    source = source.strip()
    destination = destination.strip()

    if not source or not destination:
        return []

    travel_date = date.fromisoformat(journey_date)
    travel_time = time.fromisoformat(departure_time)

    departure_seconds = (
        travel_time.hour * 3600
        + travel_time.minute * 60
        + travel_time.second
    )

    weekdays = [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday"
    ]

    weekday = weekdays[travel_date.weekday()]

    query = text(f"""
        WITH active_trips AS MATERIALIZED (
            SELECT
                t.trip_id,
                t.route_id
            FROM trips t
            JOIN calendar c
                ON t.service_id = c.service_id
            WHERE :journey_date
                BETWEEN c.start_date AND c.end_date
            AND c.{weekday} = 1
        ),

        source_stops AS MATERIALIZED (
            SELECT stop_id, stop_name
            FROM stops
            WHERE stop_name ILIKE :source
        ),

        destination_stops AS MATERIALIZED (
            SELECT stop_id, stop_name
            FROM stops
            WHERE stop_name ILIKE :destination
        ),

        source_boardings AS MATERIALIZED (
            SELECT
                t.trip_id,
                t.route_id,
                st.stop_sequence AS boarding_sequence,
                st.stop_id AS boarding_stop_id,
                src.stop_name AS boarding_stop,
                st.departure_time AS first_departure,
                st.departure_seconds
                    AS first_departure_seconds
            FROM source_stops src
            JOIN stop_times st
                ON src.stop_id = st.stop_id
            JOIN active_trips t
                ON st.trip_id = t.trip_id
            WHERE st.departure_seconds
                BETWEEN :departure_seconds
                AND :first_departure_limit
            AND st.pickup_type IS DISTINCT FROM 1
        ),

        direct_arrivals AS MATERIALIZED (
            SELECT
                b.trip_id,
                b.boarding_sequence,
                MIN(st.arrival_seconds)
                    AS direct_arrival_seconds
            FROM source_boardings b
            JOIN stop_times st
                ON b.trip_id = st.trip_id
                AND st.stop_sequence > b.boarding_sequence
            JOIN destination_stops d
                ON st.stop_id = d.stop_id
            WHERE st.arrival_seconds >=
                b.first_departure_seconds
            AND st.drop_off_type IS DISTINCT FROM 1
            GROUP BY
                b.trip_id,
                b.boarding_sequence
        ),

        first_leg AS MATERIALIZED (
            SELECT
                b.trip_id,
                b.route_id,
                b.boarding_sequence,
                b.boarding_stop_id,
                b.boarding_stop,

                transfer.stop_id AS transfer_stop_id,
                transfer.stop_name AS transfer_stop,

                b.first_departure,
                b.first_departure_seconds,

                st.arrival_time AS first_arrival,
                st.arrival_seconds
                    AS first_arrival_seconds,

                d.direct_arrival_seconds

            FROM source_boardings b

            JOIN stop_times st
                ON b.trip_id = st.trip_id
                AND st.stop_sequence > b.boarding_sequence

            JOIN stops transfer
                ON st.stop_id = transfer.stop_id

            LEFT JOIN direct_arrivals d
                ON b.trip_id = d.trip_id
                AND b.boarding_sequence =
                    d.boarding_sequence

            WHERE st.arrival_seconds >=
                b.first_departure_seconds

            AND st.arrival_seconds <= :first_arrival_limit

            AND st.drop_off_type IS DISTINCT FROM 1

            AND st.stop_id <> b.boarding_stop_id

            AND transfer.stop_name NOT ILIKE :source

            AND transfer.stop_name NOT ILIKE :destination
        ),

        second_leg AS MATERIALIZED (
            SELECT
                t.trip_id,
                t.route_id,

                st1.stop_id AS transfer_stop_id,

                destination.stop_id AS destination_stop_id,
                destination.stop_name AS destination_stop,

                st1.departure_time AS second_departure,
                st2.arrival_time AS second_arrival,

                st1.departure_seconds
                    AS second_departure_seconds,

                st2.arrival_seconds
                    AS second_arrival_seconds

            FROM destination_stops destination

            JOIN stop_times st2
                ON destination.stop_id = st2.stop_id

            JOIN active_trips t
                ON st2.trip_id = t.trip_id

            JOIN stop_times st1
                ON st1.trip_id = st2.trip_id
                AND st1.stop_sequence < st2.stop_sequence

            WHERE st1.departure_seconds
                BETWEEN :second_departure_min
                AND :journey_arrival_limit

            AND st2.arrival_seconds >=
                st1.departure_seconds

            AND st2.arrival_seconds <=
                :journey_arrival_limit

            AND st1.pickup_type IS DISTINCT FROM 1

            AND st2.drop_off_type IS DISTINCT FROM 1

            AND st1.stop_id <> st2.stop_id
        ),

        candidate_journeys AS (
            SELECT
                f.route_id AS first_route_id,
                s.route_id AS second_route_id,

                f.trip_id AS first_trip_id,
                s.trip_id AS second_trip_id,

                f.boarding_stop_id,
                f.transfer_stop_id,
                s.destination_stop_id,

                f.boarding_stop,
                f.transfer_stop,
                s.destination_stop,

                f.first_departure,
                f.first_arrival,
                s.second_departure,
                s.second_arrival,

                f.first_departure_seconds,
                f.first_arrival_seconds,
                s.second_departure_seconds,
                s.second_arrival_seconds,

                s.second_departure_seconds -
                f.first_arrival_seconds
                    AS transfer_waiting_seconds

            FROM first_leg f

            JOIN second_leg s
                ON f.transfer_stop_id = s.transfer_stop_id

            WHERE f.trip_id <> s.trip_id

            AND s.second_departure_seconds
                BETWEEN f.first_arrival_seconds + 300
                AND f.first_arrival_seconds + 3600

            AND (
                f.direct_arrival_seconds IS NULL
                OR f.direct_arrival_seconds >
                    s.second_arrival_seconds
            )
        ),

        deduplicated_journeys AS (
            SELECT
                *,

                ROW_NUMBER() OVER (
                    PARTITION BY
                        first_trip_id,
                        second_trip_id,
                        boarding_stop_id,
                        destination_stop_id

                    ORDER BY
                        second_arrival_seconds ASC,
                        transfer_waiting_seconds DESC,
                        first_departure_seconds DESC,
                        transfer_stop_id

                ) AS journey_rank

            FROM candidate_journeys
        ),

        ranked_journeys AS MATERIALIZED (
            SELECT *
            FROM deduplicated_journeys

            WHERE journey_rank = 1

            ORDER BY
                second_arrival_seconds ASC,
                transfer_waiting_seconds ASC,
                first_trip_id,
                second_trip_id,
                boarding_stop_id,
                destination_stop_id

            LIMIT :limit
        )

        SELECT
            r1.route_short_name AS first_bus,
            r2.route_short_name AS second_bus,

            j.first_trip_id,
            j.second_trip_id,

            j.boarding_stop_id,
            j.transfer_stop_id,
            j.destination_stop_id,

            j.boarding_stop,
            j.transfer_stop,
            j.destination_stop,

            j.first_departure,
            j.first_arrival,
            j.second_departure,
            j.second_arrival,

            ROUND(
                (j.first_departure_seconds -
                 :departure_seconds) / 60.0, 2
            ) AS initial_waiting_minutes,

            ROUND(
                (j.first_arrival_seconds -
                 j.first_departure_seconds) / 60.0, 2
            ) AS first_bus_minutes,

            ROUND(
                j.transfer_waiting_seconds / 60.0, 2
            ) AS transfer_waiting_minutes,

            ROUND(
                (j.second_arrival_seconds -
                 j.second_departure_seconds) / 60.0, 2
            ) AS second_bus_minutes,

            ROUND(
                (j.second_arrival_seconds -
                 :departure_seconds) / 60.0, 2
            ) AS total_journey_minutes,

            1 AS transfers

        FROM ranked_journeys j

        JOIN routes r1
            ON j.first_route_id = r1.route_id

        JOIN routes r2
            ON j.second_route_id = r2.route_id

        ORDER BY
            j.second_arrival_seconds ASC,
            j.transfer_waiting_seconds ASC,
            j.first_trip_id,
            j.second_trip_id,
            j.boarding_stop_id,
            j.destination_stop_id
    """)

    params = {
        "source": f"%{source}%",
        "destination": f"%{destination}%",
        "journey_date": travel_date,
        "departure_seconds": departure_seconds,
        "first_departure_limit": departure_seconds + 3600,
        "first_arrival_limit": departure_seconds + 7200,
        "second_departure_min": departure_seconds + 300,
        "journey_arrival_limit": departure_seconds + 14400,
        "limit": limit
    }

    with engine.connect() as connection:
        result = connection.execute(query, params)

        journeys = [
            dict(row)
            for row in result.mappings()
        ]

    return journeys


if __name__ == "__main__":

    print("\nBUSBRIDGE - CONNECTING ROUTES")
    print("=" * 50)

    source = input("Enter source: ")
    destination = input("Enter destination: ")
    journey_date = input("Enter date (YYYY-MM-DD): ")
    departure_time = input("Enter time (HH:MM): ")

    start = perf_counter()

    try:
        journeys = find_connecting_routes(
            source,
            destination,
            journey_date,
            departure_time
        )

        elapsed = perf_counter() - start

        print(f"\nJourneys found: {len(journeys)}")
        print(f"Search time: {elapsed:.3f} seconds")

        if not journeys:
            print("No connecting journeys found.")

        for index, journey in enumerate(journeys, 1):

            print("\n" + "=" * 50)
            print(f"Journey {index}")
            print("=" * 50)

            print(f"First bus: {journey['first_bus']}")
            print(f"Boarding stop: {journey['boarding_stop']}")
            print(f"Departure: {journey['first_departure']}")
            print(f"Transfer stop: {journey['transfer_stop']}")
            print(f"Arrival: {journey['first_arrival']}")

            print(
                f"Transfer waiting: "
                f"{journey['transfer_waiting_minutes']} min"
            )

            print(f"\nSecond bus: {journey['second_bus']}")
            print(f"Departure: {journey['second_departure']}")
            print(f"Destination: {journey['destination_stop']}")
            print(f"Arrival: {journey['second_arrival']}")

            print(
                f"\nTotal journey time: "
                f"{journey['total_journey_minutes']} min"
            )

            print(f"Transfers: {journey['transfers']}")

    except Exception as error:
        print(f"\nError: {error}")
