
from time import perf_counter

from src.routing.raptor.transit_network import TransitNetwork

from src.routing.raptor.multi_transfer_engine import (
    MultiTransferEngine
)

from src.routing.raptor.raptor_engine import (
    time_to_seconds,
    seconds_to_time
)


def discover_destinations(
    network,
    source,
    departure_time,
    transfer_buffer_minutes=5
):

    engine = MultiTransferEngine(network)

    requested_seconds = time_to_seconds(
        departure_time
    )

    transfer_buffer = (
        transfer_buffer_minutes * 60
    )

    source_stops = network.find_stops(source)

    if not source_stops:

        raise ValueError("Source stop not found.")

    source_stop_ids = {
        stop["stop_id"]
        for stop in source_stops
    }

    all_arrivals = {
        0: {
            stop_id: requested_seconds
            for stop_id in source_stop_ids
        }
    }

    all_parents = {0: {}}

    print("\nDISCOVERING REACHABLE DESTINATIONS")
    print("=" * 55)

    total_start = perf_counter()

    for round_number in range(1, 4):

        start = perf_counter()

        result = engine.scan_round(
            all_arrivals[round_number - 1],
            all_parents[round_number - 1],
            round_number,
            transfer_buffer
        )

        all_arrivals[round_number] = (
            result["arrivals"]
        )

        all_parents[round_number] = (
            result["parents"]
        )

        print(f"\nRound {round_number}")

        print(
            "Reachable stops:",
            len(result["arrivals"])
        )

        print(
            "Scanned trips:",
            result["scanned_trips"]
        )

        print(
            f"Search time: "
            f"{perf_counter() - start:.6f} seconds"
        )

    round_zero_stops = set(all_arrivals[0])

    round_one_stops = set(all_arrivals[1])

    round_two_stops = set(all_arrivals[2])

    round_three_stops = set(all_arrivals[3])

    previously_reachable = (
        round_zero_stops
        | round_one_stops
        | round_two_stops
    )

    two_transfer_only = (
        round_three_stops
        - previously_reachable
    )

    # Exclude destination names that also match
    # stops reachable with fewer transfers.

    previously_reachable_names = {
        network.stops[stop_id]["stop_name"].casefold()
        for stop_id in previously_reachable
    }

    candidates = []

    for stop_id in two_transfer_only:

        stop_name = network.stops[
            stop_id
        ]["stop_name"]

        normalized_name = stop_name.casefold()

        if not normalized_name.strip():

            continue

        if any(
            normalized_name in reachable_name
            for reachable_name
            in previously_reachable_names
        ):

            continue

        arrival_seconds = all_arrivals[3][
            stop_id
        ]

        candidates.append({
            "stop_id": stop_id,
            "stop_name": stop_name,
            "arrival_seconds": arrival_seconds,
            "total_minutes": round(
                (
                    arrival_seconds
                    - requested_seconds
                ) / 60,
                2
            )
        })

    candidates.sort(
        key=lambda candidate: (
            candidate["arrival_seconds"],
            candidate["stop_id"]
        )
    )

    unique_candidates = []

    seen_names = set()

    for candidate in candidates:

        name = candidate["stop_name"].casefold()

        if name in seen_names:

            continue

        seen_names.add(name)

        unique_candidates.append(candidate)

    print("\nDISCOVERY SUMMARY")
    print("=" * 55)

    print("Source:", source)

    print("Requested time:", departure_time)

    print(
        "Round 1 reachable stops:",
        len(round_one_stops)
    )

    print(
        "Round 2 reachable stops:",
        len(round_two_stops)
    )

    print(
        "Round 3 reachable stops:",
        len(round_three_stops)
    )

    print(
        "New stops discovered in Round 3:",
        len(two_transfer_only)
    )

    print(
        "Unique destination name candidates:",
        len(unique_candidates)
    )

    print(
        f"Total discovery time: "
        f"{perf_counter() - total_start:.6f} seconds"
    )

    print("\nTOP 20 TWO-TRANSFER DESTINATIONS")
    print("=" * 55)

    for index, candidate in enumerate(
        unique_candidates[:20],
        start=1
    ):

        print(f"\nDestination {index}")

        print(
            "Stop:",
            candidate["stop_name"]
        )

        print(
            "Stop ID:",
            candidate["stop_id"]
        )

        print(
            "Earliest arrival:",
            seconds_to_time(
                candidate["arrival_seconds"]
            )
        )

        print(
            "Total journey:",
            candidate["total_minutes"],
            "min"
        )

        print("Transfers: 2")

    return unique_candidates


if __name__ == "__main__":

    print("\nBUSBRIDGE - DESTINATION DISCOVERY")
    print("=" * 55)

    try:

        service_date = input(
            "Enter service date (YYYY-MM-DD): "
        ).strip()

        network = TransitNetwork()

        network.load(service_date)

        source = input(
            "\nEnter source: "
        ).strip()

        departure_time = input(
            "Enter departure time (HH:MM): "
        ).strip()

        discover_destinations(
            network,
            source,
            departure_time
        )

    except (KeyboardInterrupt, EOFError):

        print("\nExiting destination discovery.")

    except Exception as error:

        print(f"\nDiscovery failed: {error}")
