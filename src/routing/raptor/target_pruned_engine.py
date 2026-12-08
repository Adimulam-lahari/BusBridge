
from time import perf_counter

from src.routing.raptor.transit_network import TransitNetwork

from src.routing.raptor.optimized_engine import (
    OptimizedRaptorEngine,
    display_optimization_metrics
)

from src.routing.raptor.multi_transfer_engine import (
    display_results
)

from src.routing.raptor.raptor_engine import (
    time_to_seconds
)

from src.routing.raptor.pareto_filter import (
    filter_pareto_journeys
)


class TargetPrunedEngine(OptimizedRaptorEngine):

    def scan_target_round(
        self,
        previous_arrivals,
        global_arrivals,
        round_number,
        transfer_buffer,
        best_destination_arrival
    ):

        current_arrivals = {}
        current_parents = {}

        buffer = (
            transfer_buffer
            if round_number > 1
            else 0
        )

        eligible_arrivals = {
            stop_id: arrival + buffer

            for stop_id, arrival
            in previous_arrivals.items()

            if arrival + buffer
            < best_destination_arrival
        }

        relevant_patterns = (
            self.collect_relevant_patterns(
                eligible_arrivals.keys()
            )
        )

        scanned_trips = 0
        scanned_stop_times = 0
        pruned_arrivals = 0

        skipped_trips = 0
        target_pruned_trips = 0
        target_pruned_stop_times = 0

        for pattern_id in sorted(relevant_patterns):

            pattern = self.network.patterns[
                pattern_id
            ]

            # Identify positions where boarding
            # could be possible.

            boarding_positions = [
                index

                for index, stop_id
                in enumerate(pattern.stop_ids)

                if stop_id in eligible_arrivals
            ]

            if not boarding_positions:

                continue

            first_position = boarding_positions[0]

            for trip_id in pattern.trip_ids:

                trip = self.network.trips[trip_id]

                stop_times = trip.stop_times

                # Skip trips that finished before
                # the earliest possible boarding.

                earliest_ready = min(
                    eligible_arrivals[
                        pattern.stop_ids[index]
                    ]

                    for index in boarding_positions
                )

                if (
                    stop_times[-1].arrival_seconds
                    < earliest_ready
                ):

                    skipped_trips += 1

                    continue

                # Skip trips that cannot depart
                # before the destination boundary.

                if (
                    stop_times[first_position]
                    .departure_seconds
                    >= best_destination_arrival
                ):

                    target_pruned_trips += 1

                    continue

                scanned_trips += 1

                boarding_stop_time = None
                boarding_index = None

                for index in range(
                    first_position,
                    len(stop_times)
                ):

                    stop_time = stop_times[index]

                    scanned_stop_times += 1

                    stop_id = stop_time.stop_id

                    arrival = stop_time.arrival_seconds

                    # All remaining stops are
                    # chronologically later.

                    if arrival >= best_destination_arrival:

                        target_pruned_stop_times += (
                            len(stop_times) - index
                        )

                        break

                    # Record an improved arrival.

                    if boarding_stop_time is not None:

                        if (
                            stop_time.drop_off_type == 0
                            and arrival >=
                            boarding_stop_time.departure_seconds
                        ):

                            global_best = global_arrivals.get(
                                stop_id,
                                float("inf")
                            )

                            current_best = current_arrivals.get(
                                stop_id,
                                float("inf")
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

                    # Check whether boarding is possible.

                    if boarding_stop_time is None:

                        ready_time = eligible_arrivals.get(
                            stop_id
                        )

                        if ready_time is None:

                            continue

                        if (
                            stop_time.pickup_type == 0

                            and stop_time.departure_seconds
                            >= ready_time

                            and stop_time.departure_seconds
                            < best_destination_arrival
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

            "pruned_arrivals":
                pruned_arrivals,

            "skipped_trips":
                skipped_trips,

            "target_pruned_trips":
                target_pruned_trips,

            "target_pruned_stop_times":
                target_pruned_stop_times,

            "eligible_stops":
                len(eligible_arrivals)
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

            for stop
            in self.network.find_stops(source)
        }

        destination_stop_ids = {
            stop["stop_id"]

            for stop
            in self.network.find_stops(destination)
        }

        if not source_stop_ids:

            raise ValueError("Source stop not found.")

        if not destination_stop_ids:

            raise ValueError("Destination stop not found.")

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

        best_destination_arrival = float("inf")

        round_summaries = []

        journeys = []

        for round_number in range(
            1,
            max_transfers + 2
        ):

            round_start = perf_counter()

            previous_arrivals = all_arrivals[
                round_number - 1
            ]

            if not previous_arrivals:

                break

            result = self.scan_target_round(
                previous_arrivals,
                global_arrivals,
                round_number,
                transfer_buffer,
                best_destination_arrival
            )

            current_arrivals = result["arrivals"]

            all_arrivals[round_number] = (
                current_arrivals
            )

            all_parents[round_number] = (
                result["parents"]
            )

            global_arrivals.update(
                current_arrivals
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

                arrival = current_arrivals[
                    best_destination
                ]

                if arrival < best_destination_arrival:

                    best_destination_arrival = arrival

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

                "skipped_trips":
                    result["skipped_trips"],

                "target_pruned_trips":
                    result["target_pruned_trips"],

                "target_pruned_stop_times":
                    result["target_pruned_stop_times"],

                "eligible_stops":
                    result["eligible_stops"],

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


def display_target_metrics(result):

    print("\nTARGET PRUNING METRICS")
    print("=" * 55)

    for summary in result["round_summaries"]:

        print(f"\nRound {summary['round']}")

        print(
            "Eligible boarding stops:",
            summary["eligible_stops"]
        )

        print(
            "Expired trips skipped:",
            summary["skipped_trips"]
        )

        print(
            "Target-pruned trips:",
            summary["target_pruned_trips"]
        )

        print(
            "Target-pruned stop times:",
            summary["target_pruned_stop_times"]
        )

    print("\nTOTAL WORK")
    print("=" * 55)

    print(
        "Total scanned trips:",
        sum(
            summary["scanned_trips"]

            for summary
            in result["round_summaries"]
        )
    )

    print(
        "Total scanned stop times:",
        sum(
            summary["scanned_stop_times"]

            for summary
            in result["round_summaries"]
        )
    )


if __name__ == "__main__":

    print("\nBUSBRIDGE - TARGET PRUNED RAPTOR")
    print("=" * 55)

    try:

        service_date = input(
            "Enter service date (YYYY-MM-DD): "
        ).strip()

        network = TransitNetwork()

        network.load(service_date)

        engine = TargetPrunedEngine(network)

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

                display_optimization_metrics(result)

                display_target_metrics(result)

            except ValueError as error:

                print(f"Invalid input: {error}")

    except (KeyboardInterrupt, EOFError):

        print("\nExiting RAPTOR engine.")

    except Exception as error:

        print(f"\nRAPTOR engine failed: {error}")
