
from datetime import datetime
from time import perf_counter

from src.routing.raptor.transit_network import TransitNetwork


def time_to_seconds(value):

    selected_time = datetime.strptime(
        value, "%H:%M"
    ).time()

    return (
        selected_time.hour * 3600
        + selected_time.minute * 60
        + selected_time.second
    )


def seconds_to_time(seconds):

    hours = seconds // 3600

    minutes = (seconds % 3600) // 60

    remaining_seconds = seconds % 60

    return (
        f"{hours:02d}:"
        f"{minutes:02d}:"
        f"{remaining_seconds:02d}"
    )


class RaptorEngine:

    def __init__(self, network):

        self.network = network

    def initialize_round_zero(
        self,
        source_stop_ids,
        departure_seconds
    ):

        earliest_arrivals = {}

        for stop_id in source_stop_ids:

            earliest_arrivals[stop_id] = (
                departure_seconds
            )

        return earliest_arrivals

    def collect_relevant_patterns(
        self,
        marked_stops
    ):

        relevant_patterns = set()

        for stop_id in marked_stops:

            patterns = (
                self.network.stop_to_patterns.get(
                    stop_id,
                    set()
                )
            )

            relevant_patterns.update(patterns)

        return relevant_patterns

    def scan_round_one(
        self,
        previous_arrivals,
        relevant_patterns
    ):

        earliest_arrivals = {}

        parents = {}

        scanned_trips = 0

        for pattern_id in sorted(relevant_patterns):

            pattern = self.network.patterns[
                pattern_id
            ]

            for trip_id in pattern.trip_ids:

                trip = self.network.trips[
                    trip_id
                ]

                scanned_trips += 1

                boarding_stop_time = None

                boarding_index = None

                for index, stop_time in enumerate(
                    trip.stop_times
                ):

                    stop_id = stop_time.stop_id

                    # Check whether the passenger
                    # can get off at this stop.

                    if boarding_stop_time is not None:

                        if (
                            stop_time.drop_off_type != 1
                            and stop_time.arrival_seconds
                            >= boarding_stop_time.departure_seconds
                        ):

                            arrival = (
                                stop_time.arrival_seconds
                            )

                            existing_arrival = (
                                earliest_arrivals.get(
                                    stop_id,
                                    float("inf")
                                )
                            )

                            if arrival < existing_arrival:

                                earliest_arrivals[
                                    stop_id
                                ] = arrival

                                parents[stop_id] = {
                                    "trip_id": trip_id,

                                    "bus_number":
                                        trip.bus_number,

                                    "boarding_stop_id":
                                        boarding_stop_time.stop_id,

                                    "destination_stop_id":
                                        stop_id,

                                    "departure_seconds":
                                        boarding_stop_time.departure_seconds,

                                    "arrival_seconds":
                                        arrival,

                                    "intermediate_stops":
                                        index - boarding_index - 1
                                }

                    # Check whether the passenger
                    # can board this trip.

                    if boarding_stop_time is None:

                        ready_time = (
                            previous_arrivals.get(
                                stop_id
                            )
                        )

                        if (
                            ready_time is not None
                            and stop_time.pickup_type != 1
                            and stop_time.departure_seconds
                            >= ready_time
                        ):

                            boarding_stop_time = stop_time

                            boarding_index = index

        return {
            "earliest_arrivals": earliest_arrivals,
            "parents": parents,
            "scanned_trips": scanned_trips
        }

    def find_direct_journey(
        self,
        source,
        destination,
        departure_time
    ):

        start = perf_counter()

        source = source.strip()
        destination = destination.strip()

        if not source or not destination:

            raise ValueError(
                "Source and destination are required."
            )

        if source.casefold() == destination.casefold():

            raise ValueError(
                "Source and destination cannot be the same."
            )

        departure_seconds = time_to_seconds(
            departure_time
        )

        source_stops = self.network.find_stops(
            source
        )

        destination_stops = self.network.find_stops(
            destination
        )

        source_stop_ids = {
            stop["stop_id"]
            for stop in source_stops
        }

        destination_stop_ids = {
            stop["stop_id"]
            for stop in destination_stops
        }

        # Round 0

        round_zero = self.initialize_round_zero(
            source_stop_ids,
            departure_seconds
        )

        # Collect relevant route patterns

        relevant_patterns = (
            self.collect_relevant_patterns(
                source_stop_ids
            )
        )

        # Round 1

        round_one = self.scan_round_one(
            round_zero,
            relevant_patterns
        )

        earliest_arrivals = round_one[
            "earliest_arrivals"
        ]

        parents = round_one["parents"]

        reachable_destinations = [
            stop_id
            for stop_id in destination_stop_ids
            if stop_id in earliest_arrivals
        ]

        journey = None

        if reachable_destinations:

            best_destination = min(
                reachable_destinations,
                key=lambda stop_id: (
                    earliest_arrivals[stop_id],
                    stop_id
                )
            )

            parent = parents[best_destination]

            boarding_stop = self.network.stops[
                parent["boarding_stop_id"]
            ]

            destination_stop = self.network.stops[
                parent["destination_stop_id"]
            ]

            waiting_seconds = (
                parent["departure_seconds"]
                - departure_seconds
            )

            travel_seconds = (
                parent["arrival_seconds"]
                - parent["departure_seconds"]
            )

            total_seconds = (
                parent["arrival_seconds"]
                - departure_seconds
            )

            journey = {
                "bus_number": parent["bus_number"],

                "trip_id": parent["trip_id"],

                "boarding_stop":
                    boarding_stop["stop_name"],

                "destination_stop":
                    destination_stop["stop_name"],

                "departure_time": seconds_to_time(
                    parent["departure_seconds"]
                ),

                "arrival_time": seconds_to_time(
                    parent["arrival_seconds"]
                ),

                "waiting_minutes": round(
                    waiting_seconds / 60, 2
                ),

                "travel_minutes": round(
                    travel_seconds / 60, 2
                ),

                "total_journey_minutes": round(
                    total_seconds / 60, 2
                ),

                "intermediate_stops":
                    parent["intermediate_stops"],

                "transfers": 0
            }

        return {
            "source": source,

            "destination": destination,

            "source_stops": len(source_stop_ids),

            "destination_stops":
                len(destination_stop_ids),

            "relevant_patterns":
                len(relevant_patterns),

            "scanned_trips":
                round_one["scanned_trips"],

            "reachable_stops":
                len(earliest_arrivals),

            "reachable_destination_stops":
                len(reachable_destinations),

            "journey": journey,

            "search_time": round(
                perf_counter() - start,
                6
            )
        }


def display_result(result):

    print("\nRAPTOR SEARCH SUMMARY")
    print("=" * 55)

    print("Source:", result["source"])

    print("Destination:", result["destination"])

    print(
        "Matching source stops:",
        result["source_stops"]
    )

    print(
        "Matching destination stops:",
        result["destination_stops"]
    )

    print(
        "Relevant route patterns:",
        result["relevant_patterns"]
    )

    print(
        "Scanned trips:",
        result["scanned_trips"]
    )

    print(
        "Reachable stops:",
        result["reachable_stops"]
    )

    print(
        "Reachable destination stops:",
        result["reachable_destination_stops"]
    )

    print(
        f"Search time: "
        f"{result['search_time']:.6f} seconds"
    )

    journey = result["journey"]

    if journey is None:

        print("\nNo direct journey found.")

        return

    print("\nBEST DIRECT JOURNEY")
    print("=" * 55)

    print("Bus:", journey["bus_number"])

    print("Trip ID:", journey["trip_id"])

    print("Boarding stop:", journey["boarding_stop"])

    print("Destination:", journey["destination_stop"])

    print("Departure:", journey["departure_time"])

    print("Arrival:", journey["arrival_time"])

    print(
        "Initial waiting:",
        journey["waiting_minutes"],
        "min"
    )

    print(
        "Bus travel:",
        journey["travel_minutes"],
        "min"
    )

    print(
        "Total journey:",
        journey["total_journey_minutes"],
        "min"
    )

    print(
        "Intermediate stops:",
        journey["intermediate_stops"]
    )

    print("Transfers:", journey["transfers"])


if __name__ == "__main__":

    print("\nBUSBRIDGE - RAPTOR ROUTING ENGINE")
    print("=" * 55)

    service_date = input(
        "Enter service date (YYYY-MM-DD): "
    ).strip()

    try:

        network = TransitNetwork()

        network.load(service_date)

        engine = RaptorEngine(network)

        # Reuse the loaded network for
        # multiple journey searches.

        while True:

            print("\nNEW JOURNEY SEARCH")
            print("=" * 55)

            source = input(
                "Enter source (or exit): "
            ).strip()

            if source.casefold() == "exit":

                print("Exiting RAPTOR engine.")

                break

            destination = input(
                "Enter destination: "
            ).strip()

            departure_time = input(
                "Enter departure time (HH:MM): "
            ).strip()

            try:

                result = engine.find_direct_journey(
                    source,
                    destination,
                    departure_time
                )

                display_result(result)

            except ValueError as error:

                print(f"Invalid input: {error}")

    except Exception as error:

        print(f"RAPTOR engine failed: {error}")
