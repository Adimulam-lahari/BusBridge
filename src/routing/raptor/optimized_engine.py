
from time import perf_counter

from src.routing.raptor.transit_network import (
    TransitNetwork
)

from src.routing.raptor.multi_transfer_engine import (
    MultiTransferEngine,
    display_results
)

from src.routing.raptor.raptor_engine import (
    time_to_seconds
)

from src.routing.raptor.pareto_filter import (
    filter_pareto_journeys
)


class OptimizedRaptorEngine(MultiTransferEngine):

    def scan_optimized_round(
        self,
        previous_arrivals,
        global_arrivals,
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
        scanned_stop_times = 0
        pruned_arrivals = 0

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

                    scanned_stop_times += 1

                    stop_id = stop_time.stop_id

                    # Process possible arrival.

                    if boarding_stop_time is not None:

                        if (
                            stop_time.drop_off_type == 0
                            and stop_time.arrival_seconds
                            >= boarding_stop_time.departure_seconds
                        ):

                            arrival = (
                                stop_time.arrival_seconds
                            )

                            global_best = (
                                global_arrivals.get(
                                    stop_id,
                                    float("inf")
                                )
                            )

                            current_best = (
                                current_arrivals.get(
                                    stop_id,
                                    float("inf")
                                )
                            )

                            if (
                                arrival < global_best
                                and arrival < current_best
                            ):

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

                            else:

                                pruned_arrivals += 1

                    # Check possible boarding.

                    if boarding_stop_time is None:

                        ready_time = (
                            previous_arrivals.get(
                                stop_id
                            )
                        )

                        if ready_time is None:

                            continue

                        if round_number > 1:

                            ready_time += transfer_buffer

                        if (
                            stop_time.pickup_type == 0
                            and stop_time.departure_seconds
                            >= ready_time
                        ):

                            boarding_stop_time = stop_time

                            boarding_index = index

        return {
            "arrivals": current_arrivals,
            "parents": current_parents,

            "relevant_patterns":
                len(relevant_patterns),

            "scanned_trips": scanned_trips,

            "scanned_stop_times":
                scanned_stop_times,

            "pruned_arrivals": pruned_arrivals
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

        if not 0 <= max_transfers <= 3:

            raise ValueError(
                "Maximum transfers must be between 0 and 3."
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

        source_stop_ids = {
            stop["stop_id"]
            for stop in self.network.find_stops(source)
        }

        destination_stop_ids = {
            stop["stop_id"]
            for stop in self.network.find_stops(destination)
        }

        if not source_stop_ids:

            raise ValueError("Source stop not found.")

        if not destination_stop_ids:

            raise ValueError("Destination stop not found.")

        # Round 0 initialization.

        all_arrivals = {
            0: {
                stop_id: requested_seconds
                for stop_id in source_stop_ids
            }
        }

        all_parents = {0: {}}

        global_arrivals = dict(
            all_arrivals[0]
        )

        round_summaries = []
        journeys = []

        for round_number in range(
            1, max_transfers + 2
        ):

            round_start = perf_counter()

            previous_arrivals = all_arrivals[
                round_number - 1
            ]

            if not previous_arrivals:

                break

            result = self.scan_optimized_round(
                previous_arrivals,
                global_arrivals,
                round_number,
                transfer_buffer
            )

            current_arrivals = result["arrivals"]

            all_arrivals[round_number] = (
                current_arrivals
            )

            all_parents[round_number] = (
                result["parents"]
            )

            # Update global labels only after
            # the entire round is completed.

            for stop_id, arrival in (
                current_arrivals.items()
            ):

                global_arrivals[stop_id] = arrival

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

                "scanned_stop_times":
                    result["scanned_stop_times"],

                "pruned_arrivals":
                    result["pruned_arrivals"],

                "reachable_stops":
                    len(current_arrivals),

                "global_reachable_stops":
                    len(global_arrivals),

                "reachable_destinations":
                    len(reachable_destinations),

                "search_time": round(
                    perf_counter() - round_start,
                    6
                )
            })

        original_journey_count = len(journeys)

        journeys = filter_pareto_journeys(
            journeys
        )

        return {

            "source": source,

            "destination": destination,

            "source_stops": len(source_stop_ids),

            "destination_stops":
                len(destination_stop_ids),

            "round_summaries": round_summaries,

            "journeys": journeys,

            "original_journey_count":
                original_journey_count,

            "pareto_journey_count":
                len(journeys),

            "search_time": round(
                perf_counter() - start,
                6
            )
        }


def display_optimization_metrics(result):

    print("\nOPTIMIZATION METRICS")
    print("=" * 55)

    for summary in result["round_summaries"]:

        print(f"\nRound {summary['round']}")

        print(
            "Improved stops:",
            summary["reachable_stops"]
        )

        print(
            "Globally reachable stops:",
            summary["global_reachable_stops"]
        )

        print(
            "Scanned stop times:",
            summary["scanned_stop_times"]
        )

        print(
            "Pruned arrivals:",
            summary["pruned_arrivals"]
        )

    print(
        "\nJourneys before Pareto filtering:",
        result["original_journey_count"]
    )

    print(
        "Journeys after Pareto filtering:",
        result["pareto_journey_count"]
    )


if __name__ == "__main__":

    print("\nBUSBRIDGE - OPTIMIZED RAPTOR")
    print("=" * 55)

    try:

        service_date = input(
            "Enter service date (YYYY-MM-DD): "
        ).strip()

        network = TransitNetwork()

        network.load(service_date)

        engine = OptimizedRaptorEngine(network)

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

                result = engine.find_journeys(
                    source,
                    destination,
                    departure_time,
                    max_transfers=max_transfers
                )

                display_results(result)

                display_optimization_metrics(
                    result
                )

            except ValueError as error:

                print(f"Invalid input: {error}")

    except (KeyboardInterrupt, EOFError):

        print("\nExiting RAPTOR engine.")

    except Exception as error:

        print(f"\nRAPTOR engine failed: {error}")
