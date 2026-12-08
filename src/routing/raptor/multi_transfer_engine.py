
from time import perf_counter

from src.routing.raptor.transit_network import TransitNetwork

from src.routing.raptor.raptor_engine import (
    time_to_seconds,
    seconds_to_time
)


class MultiTransferEngine:

    def __init__(self, network):

        self.network = network

    def collect_relevant_patterns(self, stop_ids):

        relevant_patterns = set()

        for stop_id in stop_ids:

            relevant_patterns.update(
                self.network.stop_to_patterns.get(
                    stop_id, set()
                )
            )

        return relevant_patterns

    def scan_round(
        self,
        previous_arrivals,
        previous_parents,
        round_number,
        transfer_buffer
    ):

        current_arrivals = {}
        current_parents = {}

        relevant_patterns = (
            self.collect_relevant_patterns(
                previous_arrivals.keys()
            )
        )

        scanned_trips = 0

        for pattern_id in sorted(relevant_patterns):

            pattern = self.network.patterns[
                pattern_id
            ]

            for trip_id in pattern.trip_ids:

                trip = self.network.trips[trip_id]

                scanned_trips += 1

                boarding_stop_time = None
                boarding_index = None

                for index, stop_time in enumerate(
                    trip.stop_times
                ):

                    stop_id = stop_time.stop_id

                    # Record a possible arrival.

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
                                current_arrivals.get(
                                    stop_id,
                                    float("inf")
                                )
                            )

                            if arrival < existing_arrival:

                                current_arrivals[
                                    stop_id
                                ] = arrival

                                current_parents[stop_id] = {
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
                                        index - boarding_index - 1,

                                    "previous_round":
                                        round_number - 1
                                }

                    # Check whether boarding is possible.

                    if boarding_stop_time is None:

                        ready_time = (
                            previous_arrivals.get(
                                stop_id
                            )
                        )

                        if ready_time is None:

                            continue

                        if round_number > 1:

                            previous_parent = (
                                previous_parents.get(
                                    stop_id
                                )
                            )

                            if (
                                previous_parent is not None
                                and previous_parent["trip_id"]
                                == trip_id
                            ):

                                continue

                            ready_time += transfer_buffer

                        if (
                            stop_time.pickup_type != 1
                            and stop_time.departure_seconds
                            >= ready_time
                        ):

                            boarding_stop_time = stop_time

                            boarding_index = index

        return {
            "arrivals": current_arrivals,
            "parents": current_parents,
            "relevant_patterns": len(relevant_patterns),
            "scanned_trips": scanned_trips
        }

    def reconstruct_journey(
        self,
        destination_stop_id,
        round_number,
        all_parents,
        requested_seconds
    ):

        legs = []

        current_stop_id = destination_stop_id

        current_round = round_number

        while current_round > 0:

            parent = all_parents[
                current_round
            ][current_stop_id]

            boarding_stop = self.network.stops[
                parent["boarding_stop_id"]
            ]

            destination_stop = self.network.stops[
                parent["destination_stop_id"]
            ]

            leg = {
                "bus_number": parent["bus_number"],

                "trip_id": parent["trip_id"],

                "boarding_stop":
                    boarding_stop["stop_name"],

                "destination_stop":
                    destination_stop["stop_name"],

                "departure_seconds":
                    parent["departure_seconds"],

                "arrival_seconds":
                    parent["arrival_seconds"],

                "intermediate_stops":
                    parent["intermediate_stops"]
            }

            legs.append(leg)

            current_stop_id = (
                parent["boarding_stop_id"]
            )

            current_round = (
                parent["previous_round"]
            )

        legs.reverse()

        initial_waiting = (
            legs[0]["departure_seconds"]
            - requested_seconds
        )

        total_bus_travel = sum(
            leg["arrival_seconds"]
            - leg["departure_seconds"]
            for leg in legs
        )

        transfer_waiting = 0

        for index in range(1, len(legs)):

            waiting = (
                legs[index]["departure_seconds"]
                - legs[index - 1]["arrival_seconds"]
            )

            legs[index]["transfer_waiting_seconds"] = (
                waiting
            )

            transfer_waiting += waiting

        arrival_seconds = legs[-1]["arrival_seconds"]

        total_journey = (
            arrival_seconds - requested_seconds
        )

        return {
            "legs": legs,

            "transfers": len(legs) - 1,

            "arrival_seconds": arrival_seconds,

            "departure_time": seconds_to_time(
                legs[0]["departure_seconds"]
            ),

            "arrival_time": seconds_to_time(
                arrival_seconds
            ),

            "initial_waiting_minutes": round(
                initial_waiting / 60, 2
            ),

            "transfer_waiting_minutes": round(
                transfer_waiting / 60, 2
            ),

            "bus_travel_minutes": round(
                total_bus_travel / 60, 2
            ),

            "total_journey_minutes": round(
                total_journey / 60, 2
            )
        }

    def find_journeys(
        self,
        source,
        destination,
        departure_time,
        max_transfers=2,
        transfer_buffer_minutes=5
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

        if max_transfers < 0:

            raise ValueError(
                "Maximum transfers cannot be negative."
            )

        if transfer_buffer_minutes < 0:

            raise ValueError(
                "Transfer buffer cannot be negative."
            )

        requested_seconds = time_to_seconds(
            departure_time
        )

        transfer_buffer = (
            transfer_buffer_minutes * 60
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

        if not source_stop_ids:

            raise ValueError("Source stop not found.")

        if not destination_stop_ids:

            raise ValueError(
                "Destination stop not found."
            )

        # Round 0: initialize source stops.

        all_arrivals = {
            0: {
                stop_id: requested_seconds
                for stop_id in source_stop_ids
            }
        }

        all_parents = {0: {}}

        round_summaries = []

        journeys = []

        max_rounds = max_transfers + 1

        for round_number in range(
            1, max_rounds + 1
        ):

            round_start = perf_counter()

            previous_arrivals = all_arrivals[
                round_number - 1
            ]

            previous_parents = all_parents[
                round_number - 1
            ]

            if not previous_arrivals:

                break

            result = self.scan_round(
                previous_arrivals,
                previous_parents,
                round_number,
                transfer_buffer
            )

            current_arrivals = result["arrivals"]

            current_parents = result["parents"]

            all_arrivals[round_number] = (
                current_arrivals
            )

            all_parents[round_number] = (
                current_parents
            )

            reachable_destinations = [
                stop_id
                for stop_id in destination_stop_ids
                if stop_id in current_arrivals
            ]

            if reachable_destinations:

                best_destination = min(
                    reachable_destinations,
                    key=lambda stop_id: (
                        current_arrivals[stop_id],
                        stop_id
                    )
                )

                journey = self.reconstruct_journey(
                    best_destination,
                    round_number,
                    all_parents,
                    requested_seconds
                )

                journeys.append(journey)

            round_summaries.append({
                "round": round_number,

                "transfers": round_number - 1,

                "relevant_patterns":
                    result["relevant_patterns"],

                "scanned_trips":
                    result["scanned_trips"],

                "reachable_stops":
                    len(current_arrivals),

                "reachable_destinations":
                    len(reachable_destinations),

                "search_time": round(
                    perf_counter() - round_start, 6
                )
            })

        # Prefer earlier arrival, then fewer transfers.

        journeys.sort(
            key=lambda journey: (
                journey["arrival_seconds"],
                journey["transfers"]
            )
        )

        return {
            "source": source,

            "destination": destination,

            "source_stops": len(source_stop_ids),

            "destination_stops":
                len(destination_stop_ids),

            "round_summaries": round_summaries,

            "journeys": journeys,

            "search_time": round(
                perf_counter() - start, 6
            )
        }


def display_results(result):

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

    for summary in result["round_summaries"]:

        print(
            f"\nROUND {summary['round']}"
        )

        print("-" * 40)

        print("Transfers:", summary["transfers"])

        print(
            "Relevant patterns:",
            summary["relevant_patterns"]
        )

        print(
            "Scanned trips:",
            summary["scanned_trips"]
        )

        print(
            "Reachable stops:",
            summary["reachable_stops"]
        )

        print(
            "Reachable destinations:",
            summary["reachable_destinations"]
        )

        print(
            "Search time:",
            summary["search_time"],
            "seconds"
        )

    print("\nTOTAL SEARCH TIME")
    print("=" * 55)

    print(result["search_time"], "seconds")

    if not result["journeys"]:

        print("\nNo journey found.")

        return

    for index, journey in enumerate(
        result["journeys"], start=1
    ):

        print("\n" + "=" * 55)

        if index == 1:

            print("OPTION 1 - RECOMMENDED")

        else:

            print(f"OPTION {index}")

        print("=" * 55)

        print("Transfers:", journey["transfers"])

        print(
            "Departure:",
            journey["departure_time"]
        )

        print("Arrival:", journey["arrival_time"])

        print(
            "Initial waiting:",
            journey["initial_waiting_minutes"],
            "min"
        )

        print(
            "Transfer waiting:",
            journey["transfer_waiting_minutes"],
            "min"
        )

        print(
            "Total bus travel:",
            journey["bus_travel_minutes"],
            "min"
        )

        print(
            "Total journey:",
            journey["total_journey_minutes"],
            "min"
        )

        for leg_index, leg in enumerate(
            journey["legs"], start=1
        ):

            if leg_index > 1:

                print("\nCHANGE BUS")

                print(
                    "Transfer stop:",
                    leg["boarding_stop"]
                )

                print(
                    "Transfer waiting:",
                    round(
                        leg["transfer_waiting_seconds"]
                        / 60, 2
                    ),
                    "min"
                )

            print(f"\nLEG {leg_index}")
            print("-" * 40)

            print("Bus:", leg["bus_number"])

            print("Trip ID:", leg["trip_id"])

            print(
                "Board at:",
                leg["boarding_stop"]
            )

            print(
                "Departure:",
                seconds_to_time(
                    leg["departure_seconds"]
                )
            )

            print(
                "Get off at:",
                leg["destination_stop"]
            )

            print(
                "Arrival:",
                seconds_to_time(
                    leg["arrival_seconds"]
                )
            )

            print(
                "Intermediate stops:",
                leg["intermediate_stops"]
            )


if __name__ == "__main__":

    print("\nBUSBRIDGE - MULTI-TRANSFER RAPTOR")
    print("=" * 55)

    try:

        service_date = input(
            "Enter service date (YYYY-MM-DD): "
        ).strip()

        network = TransitNetwork()

        network.load(service_date)

        engine = MultiTransferEngine(network)

        while True:

            print("\nNEW JOURNEY SEARCH")
            print("=" * 55)

            source = input(
                "Enter source (or exit): "
            ).strip()

            if source.casefold() == "exit":

                print("Exiting RAPTOR engine.")

                break

            if not source:

                print("Please enter a source.")

                continue

            destination = input(
                "Enter destination: "
            ).strip()

            departure_time = input(
                "Enter departure time (HH:MM): "
            ).strip()

            try:

                max_transfers = int(
                    input(
                        "Maximum transfers (0-3): "
                    )
                )

                if not 0 <= max_transfers <= 3:

                    raise ValueError(
                        "Enter a value between 0 and 3."
                    )

                result = engine.find_journeys(
                    source,
                    destination,
                    departure_time,
                    max_transfers=max_transfers,
                    transfer_buffer_minutes=5
                )

                display_results(result)

            except ValueError as error:

                print(f"Invalid input: {error}")

    except (KeyboardInterrupt, EOFError):

        print("\nExiting RAPTOR engine.")

    except Exception as error:

        print(f"\nRAPTOR engine failed: {error}")
