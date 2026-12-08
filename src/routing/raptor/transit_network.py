
from dataclasses import dataclass
from datetime import date
from collections import defaultdict
from time import perf_counter

from sqlalchemy import text

from src.db_connection import engine


@dataclass(slots=True)
class StopTime:

    stop_id: str
    stop_sequence: int
    arrival_seconds: int
    departure_seconds: int
    pickup_type: int
    drop_off_type: int


@dataclass(slots=True)
class Trip:

    trip_id: str
    route_id: str
    bus_number: str
    stop_times: list


@dataclass(slots=True)
class RoutePattern:

    pattern_id: int
    route_id: str
    stop_ids: tuple
    trip_ids: list


class TransitNetwork:

    def __init__(self):

        self.stops = {}
        self.trips = {}
        self.patterns = {}
        self.stop_to_patterns = defaultdict(set)

        self.service_date = None
        self.total_stop_times = 0

    def load_stops(self, connection):

        query = text("""
            SELECT
                stop_id,
                stop_name
            FROM stops
        """)

        result = connection.execute(query)

        for row in result.mappings():

            self.stops[row["stop_id"]] = {
                "stop_id": row["stop_id"],
                "stop_name": row["stop_name"]
            }

    def load_trips(self, connection, service_date):

        weekdays = [
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday"
        ]

        weekday = weekdays[service_date.weekday()]

        query = text(f"""
            SELECT
                t.trip_id,
                t.route_id,
                r.route_short_name,

                st.stop_id,
                st.stop_sequence,
                st.arrival_seconds,
                st.departure_seconds,

                st.pickup_type,
                st.drop_off_type

            FROM trips t

            JOIN calendar c
                ON t.service_id = c.service_id

            JOIN routes r
                ON t.route_id = r.route_id

            JOIN stop_times st
                ON t.trip_id = st.trip_id

            WHERE
                :service_date BETWEEN
                    c.start_date AND c.end_date

                AND c.{weekday} = 1

            ORDER BY
                t.trip_id,
                st.stop_sequence
        """)

        result = connection.execution_options(
            yield_per=10000
        ).execute(
            query,
            {"service_date": service_date}
        )

        try:

            for row in result.mappings():

                trip_id = row["trip_id"]

                if trip_id not in self.trips:

                    self.trips[trip_id] = Trip(
                        trip_id=trip_id,
                        route_id=row["route_id"],
                        bus_number=row["route_short_name"],
                        stop_times=[]
                    )

                stop_time = StopTime(
                    stop_id=row["stop_id"],
                    stop_sequence=row["stop_sequence"],
                    arrival_seconds=row["arrival_seconds"],
                    departure_seconds=row["departure_seconds"],
                    pickup_type=row["pickup_type"],
                    drop_off_type=row["drop_off_type"]
                )

                self.trips[trip_id].stop_times.append(
                    stop_time
                )

                self.total_stop_times += 1

                if self.total_stop_times % 100000 == 0:

                    print(
                        f"Loaded stop times: "
                        f"{self.total_stop_times:,}",
                        flush=True
                    )

        finally:

            result.close()

    def build_route_patterns(self):

        pattern_lookup = {}

        for trip in self.trips.values():

            stop_ids = tuple(
                stop_time.stop_id
                for stop_time in trip.stop_times
            )

            pattern_key = (
                trip.route_id,
                stop_ids
            )

            if pattern_key not in pattern_lookup:

                pattern_id = len(self.patterns) + 1

                pattern_lookup[pattern_key] = pattern_id

                self.patterns[pattern_id] = RoutePattern(
                    pattern_id=pattern_id,
                    route_id=trip.route_id,
                    stop_ids=stop_ids,
                    trip_ids=[]
                )

            pattern_id = pattern_lookup[pattern_key]

            self.patterns[pattern_id].trip_ids.append(
                trip.trip_id
            )

        for pattern in self.patterns.values():

            pattern.trip_ids.sort(
                key=lambda trip_id: (
                    self.trips[trip_id]
                    .stop_times[0]
                    .departure_seconds,
                    trip_id
                )
            )

    def build_stop_to_pattern_index(self):

        for pattern_id, pattern in self.patterns.items():

            for stop_id in pattern.stop_ids:

                self.stop_to_patterns[stop_id].add(
                    pattern_id
                )

    def find_stops(self, stop_name):

        search_name = stop_name.strip().casefold()

        if not search_name:

            return []

        return [
            stop
            for stop in self.stops.values()
            if search_name in stop["stop_name"].casefold()
        ]

    def load(self, service_date):

        selected_date = date.fromisoformat(
            service_date
        )

        self.stops.clear()
        self.trips.clear()
        self.patterns.clear()
        self.stop_to_patterns.clear()

        self.total_stop_times = 0
        self.service_date = selected_date

        total_start = perf_counter()

        with engine.connect() as connection:

            print("\nLoading bus stops...")

            start = perf_counter()

            self.load_stops(connection)

            print(
                f"Stops loaded: {len(self.stops):,}"
            )

            print(
                f"Time: {perf_counter() - start:.3f} seconds"
            )

            print("\nLoading active trips and stop times...")

            start = perf_counter()

            self.load_trips(
                connection,
                selected_date
            )

            print(
                f"Trips loaded: {len(self.trips):,}"
            )

            print(
                f"Stop times loaded: "
                f"{self.total_stop_times:,}"
            )

            print(
                f"Time: {perf_counter() - start:.3f} seconds"
            )

        print("\nBuilding route patterns...")

        start = perf_counter()

        self.build_route_patterns()

        print(
            f"Patterns created: {len(self.patterns):,}"
        )

        print(
            f"Time: {perf_counter() - start:.3f} seconds"
        )

        print("\nBuilding stop-to-pattern index...")

        start = perf_counter()

        self.build_stop_to_pattern_index()

        print(
            f"Indexed stops: "
            f"{len(self.stop_to_patterns):,}"
        )

        print(
            f"Time: {perf_counter() - start:.3f} seconds"
        )

        print("\nNETWORK SUMMARY")
        print("=" * 55)

        print("Service date:", self.service_date)
        print(f"Total stops: {len(self.stops):,}")
        print(f"Active trips: {len(self.trips):,}")
        print(f"Stop times: {self.total_stop_times:,}")
        print(f"Route patterns: {len(self.patterns):,}")

        print(
            f"Indexed stops: "
            f"{len(self.stop_to_patterns):,}"
        )

        print(
            f"Total loading time: "
            f"{perf_counter() - total_start:.3f} seconds"
        )


if __name__ == "__main__":

    print("\nBUSBRIDGE - RAPTOR TRANSIT NETWORK")
    print("=" * 55)

    service_date = input(
        "Enter service date (YYYY-MM-DD): "
    ).strip()

    try:

        network = TransitNetwork()

        network.load(service_date)

        print("\nSTOP SEARCH TEST")
        print("=" * 55)

        matching_stops = network.find_stops(
            "Marathahalli"
        )

        print(
            f"Matching stops: {len(matching_stops)}"
        )

        for stop in matching_stops:

            stop_id = stop["stop_id"]

            pattern_count = len(
                network.stop_to_patterns.get(
                    stop_id,
                    set()
                )
            )

            print(
                f"\nStop: {stop['stop_name']}"
            )

            print(
                f"Stop ID: {stop_id}"
            )

            print(
                f"Available route patterns: "
                f"{pattern_count}"
            )

    except Exception as error:

        print(f"\nNetwork loading failed: {error}")
