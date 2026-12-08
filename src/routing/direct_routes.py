
from sqlalchemy import text
from src.db_connection import engine
from datetime import datetime
from time import perf_counter


def find_direct_routes(
    source,
    destination,
    travel_date,
    departure_time,
    limit=20
):

    source = source.strip()
    destination = destination.strip()

    if not source or not destination:
        return []

    selected_date = datetime.strptime(
        travel_date, "%Y-%m-%d"
    ).date()

    weekday = selected_date.weekday()

    selected_time = datetime.strptime(
        departure_time, "%H:%M"
    ).time()

    requested_seconds = (
        selected_time.hour * 3600
        + selected_time.minute * 60
        + selected_time.second
    )

    query = text("""
        WITH ranked_routes AS MATERIALIZED (

            SELECT
                t.route_id,
                t.trip_id,
                t.service_id,

                source.stop_id AS boarding_stop_id,
                source.stop_name AS boarding_stop,

                destination.stop_id AS destination_stop_id,
                destination.stop_name AS destination_stop,

                st1.stop_sequence AS boarding_sequence,
                st2.stop_sequence AS destination_sequence,

                st1.departure_time,
                st2.arrival_time,

                st1.departure_seconds,
                st2.arrival_seconds

            FROM stop_times st1

            JOIN stop_times st2
                ON st1.trip_id = st2.trip_id
                AND st1.stop_sequence < st2.stop_sequence

            JOIN stops source
                ON st1.stop_id = source.stop_id

            JOIN stops destination
                ON st2.stop_id = destination.stop_id

            JOIN trips t
                ON st1.trip_id = t.trip_id

            JOIN calendar c
                ON t.service_id = c.service_id

            WHERE source.stop_name ILIKE :source

            AND destination.stop_name ILIKE :destination

            AND :travel_date
                BETWEEN c.start_date AND c.end_date

            AND (
                CASE :weekday
                    WHEN 0 THEN c.monday
                    WHEN 1 THEN c.tuesday
                    WHEN 2 THEN c.wednesday
                    WHEN 3 THEN c.thursday
                    WHEN 4 THEN c.friday
                    WHEN 5 THEN c.saturday
                    WHEN 6 THEN c.sunday
                END
            ) = 1

            AND st1.departure_seconds >=
                :requested_seconds

            AND st2.arrival_seconds >=
                st1.departure_seconds

            AND st1.pickup_type IS DISTINCT FROM 1

            AND st2.drop_off_type IS DISTINCT FROM 1

            ORDER BY
                st2.arrival_seconds ASC,
                st1.departure_seconds ASC,
                t.trip_id ASC,
                boarding_stop_id ASC,
                destination_stop_id ASC,
                boarding_sequence ASC,
                destination_sequence ASC

            LIMIT :limit
        )

        SELECT
            r.route_id,
            r.route_short_name,
            r.route_long_name,

            j.trip_id,
            j.service_id,

            j.boarding_stop_id,
            j.boarding_stop,

            j.destination_stop_id,
            j.destination_stop,

            j.departure_time,
            j.arrival_time,

            j.departure_seconds,
            j.arrival_seconds,

            ROUND(
                (j.departure_seconds -
                 :requested_seconds) / 60.0, 2
            ) AS waiting_minutes,

            ROUND(
                (j.arrival_seconds -
                 j.departure_seconds) / 60.0, 2
            ) AS duration_minutes,

            ROUND(
                (j.arrival_seconds -
                 :requested_seconds) / 60.0, 2
            ) AS total_journey_minutes,

            (
                SELECT COUNT(*)

                FROM stop_times intermediate

                WHERE intermediate.trip_id = j.trip_id

                AND intermediate.stop_sequence >
                    j.boarding_sequence

                AND intermediate.stop_sequence <
                    j.destination_sequence

            ) AS intermediate_stops

        FROM ranked_routes j

        JOIN routes r
            ON j.route_id = r.route_id

        ORDER BY
            j.arrival_seconds ASC,
            j.departure_seconds ASC,
            j.trip_id ASC,
            j.boarding_stop_id ASC,
            j.destination_stop_id ASC,
            j.boarding_sequence ASC,
            j.destination_sequence ASC
    """)

    params = {
        "source": f"%{source}%",
        "destination": f"%{destination}%",
        "travel_date": selected_date,
        "weekday": weekday,
        "requested_seconds": requested_seconds,
        "limit": limit
    }

    with engine.connect() as connection:

        result = connection.execute(
            query,
            params
        )

        routes = [
            dict(row)
            for row in result.mappings()
        ]

    return routes


if __name__ == "__main__":

    print("\nBUSBRIDGE - DIRECT ROUTES")
    print("=" * 50)

    source = input("Enter source: ").strip()

    destination = input(
        "Enter destination: "
    ).strip()

    travel_date = input(
        "Enter travel date (YYYY-MM-DD): "
    ).strip()

    departure_time = input(
        "Enter departure time (HH:MM): "
    ).strip()

    try:

        start_time = perf_counter()

        routes = find_direct_routes(
            source,
            destination,
            travel_date,
            departure_time
        )

        elapsed = perf_counter() - start_time

        print(f"\nResults returned: {len(routes)}")
        print(f"Search time: {elapsed:.3f} seconds")

        if not routes:
            print("No direct routes found.")

        for index, route in enumerate(routes, start=1):

            print("\n" + "=" * 45)

            print(f"OPTION {index}")

            print("Bus:", route["route_short_name"])
            print("Route:", route["route_long_name"])

            print("Boarding:", route["boarding_stop"])
            print("Destination:", route["destination_stop"])

            print("Departure:", route["departure_time"])
            print("Arrival:", route["arrival_time"])

            print(
                "Waiting time:",
                route["waiting_minutes"],
                "minutes"
            )

            print(
                "Travel time:",
                route["duration_minutes"],
                "minutes"
            )

            print(
                "Total journey:",
                route["total_journey_minutes"],
                "minutes"
            )

            print(
                "Intermediate stops:",
                route["intermediate_stops"]
            )

            print("Transfers: 0")

    except ValueError:

        print(
            "Invalid date or time. "
            "Use YYYY-MM-DD and HH:MM formats."
        )

    except Exception as error:

        print(f"\nDirect route search failed: {error}")
