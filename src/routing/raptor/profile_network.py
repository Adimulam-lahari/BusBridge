
import os
import gc
import psutil

from time import perf_counter

from src.routing.raptor.transit_network import (
    TransitNetwork
)

from src.routing.raptor.target_pruned_engine import (
    TargetPrunedEngine
)


process = psutil.Process(os.getpid())


def get_memory_mb():

    return process.memory_info().rss / (1024 ** 2)


def display_memory(stage):

    process_memory = get_memory_mb()

    system_memory = psutil.virtual_memory()

    print(f"\n{stage}")
    print("-" * 55)

    print(
        f"Python process RAM: "
        f"{process_memory:.2f} MB"
    )

    print(
        f"System available RAM: "
        f"{system_memory.available / (1024 ** 2):.2f} MB"
    )

    print(
        f"System memory usage: "
        f"{system_memory.percent}%"
    )

    return process_memory


def run_profile():

    print("\nBUSBRIDGE - NETWORK MEMORY PROFILE")
    print("=" * 55)

    service_date = "2026-12-07"

    gc.collect()

    initial_memory = display_memory(
        "BEFORE NETWORK LOADING"
    )

    start = perf_counter()

    network = TransitNetwork()

    network.load(service_date)

    loading_time = perf_counter() - start

    gc.collect()

    loaded_memory = display_memory(
        "AFTER NETWORK LOADING"
    )

    network_memory = (
        loaded_memory - initial_memory
    )

    engine = TargetPrunedEngine(network)

    test_destinations = [
        "Silk Board",
        "Shoolay Circle",
        "MD Block"
    ]

    search_results = []

    for destination in test_destinations:

        print("\nJOURNEY SEARCH")
        print("=" * 55)

        print("Source: Marathahalli")

        print("Destination:", destination)

        before_search = get_memory_mb()

        result = engine.find_journeys(
            source="Marathahalli",
            destination=destination,
            departure_time="09:00",
            max_transfers=2
        )

        search_time = result["search_time"]

        gc.collect()

        after_search = display_memory(
            f"AFTER SEARCH - {destination}"
        )

        memory_change = (
            after_search - before_search
        )

        print(
            f"Search time: "
            f"{search_time:.6f} seconds"
        )

        print(
            f"Process memory change: "
            f"{memory_change:.2f} MB"
        )

        search_results.append({
            "destination": destination,
            "search_time": search_time,
            "memory_mb": after_search,
            "memory_change_mb": memory_change
        })

        del result

        gc.collect()

    print("\nFINAL MEMORY PROFILE")
    print("=" * 55)

    print("Service date:", service_date)

    print(
        f"Initial process memory: "
        f"{initial_memory:.2f} MB"
    )

    print(
        f"Loaded process memory: "
        f"{loaded_memory:.2f} MB"
    )

    print(
        f"Network loading memory increase: "
        f"{network_memory:.2f} MB"
    )

    print(
        f"Network loading time: "
        f"{loading_time:.3f} seconds"
    )

    print("\nNETWORK COUNTS")
    print("-" * 55)

    print(
        f"Stops: {len(network.stops):,}"
    )

    print(
        f"Trips: {len(network.trips):,}"
    )

    print(
        f"Stop times: {network.total_stop_times:,}"
    )

    print(
        f"Route patterns: {len(network.patterns):,}"
    )

    print("\nSEARCH MEMORY SUMMARY")
    print("-" * 55)

    for item in search_results:

        print(
            f"{item['destination']}: "
            f"{item['memory_mb']:.2f} MB | "
            f"{item['search_time']:.6f} seconds"
        )

    display_memory("FINAL PROCESS MEMORY")


if __name__ == "__main__":

    try:

        run_profile()

    except (KeyboardInterrupt, EOFError):

        print("\nMemory profiling stopped.")

    except MemoryError:

        print("\nInsufficient memory to load network.")

    except Exception as error:

        print(f"\nProfiling failed: {error}")
