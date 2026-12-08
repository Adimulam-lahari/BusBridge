
import os
import gc
import psutil

from time import perf_counter

from src.routing.raptor.network_cache import (
    NetworkCache
)

from src.routing.raptor.target_pruned_engine import (
    TargetPrunedEngine
)


def get_memory_mb():

    process = psutil.Process(os.getpid())

    return process.memory_info().rss / (1024 ** 2)


def run_tests():

    print("\nBUSBRIDGE - CACHE ROUTING VALIDATION")
    print("=" * 60)

    service_date = "2026-12-07"

    gc.collect()

    initial_memory = get_memory_mb()

    start = perf_counter()

    cache = NetworkCache()

    # Load directly from cache.
    # Do not fall back to PostgreSQL.

    network = cache.load_network(service_date)

    initialization_time = perf_counter() - start

    gc.collect()

    loaded_memory = get_memory_mb()

    engine = TargetPrunedEngine(network)

    test_cases = [

        {
            "destination": "Silk Board",

            "expected_arrival": "09:29:26",

            "expected_departure": "09:01:10",

            "expected_transfers": 0,

            "expected_buses": [
                "V-500BC"
            ],

            "expected_trips": [
                "nDrNbdzQ:KzicTemx"
            ],

            "expected_boarding_stops": [
                "Marathahalli Multiplex"
            ],

            "expected_destination_stops": [
                "Central Silk Board"
            ]
        },

        {
            "destination": "Shoolay Circle",

            "expected_arrival": "09:31:57",

            "expected_departure": "09:00:11",

            "expected_transfers": 1,

            "expected_buses": [
                "KBS-1K KBS-VSD-D41G",
                "362-C"
            ],

            "expected_trips": [
                "ifc7L3jU:zcfYIpTn",
                "hO62fqMl:HM1r4b32"
            ],

            "expected_boarding_stops": [
                "Marathahalli",
                "Life Style"
            ],

            "expected_destination_stops": [
                "Life Style",
                "Shoolay Circle"
            ]
        },

        {
            "destination": "MD Block",

            "expected_arrival": "09:56:53",

            "expected_departure": "09:00:11",

            "expected_transfers": 2,

            "expected_buses": [
                "KBS-1K KBS-VSD-D41G",
                "266-R",
                "90-E"
            ],

            "expected_trips": [
                "ifc7L3jU:zcfYIpTn",
                "IqARZVeC:mCmeDz4n",
                "B7Feah0y:IiZFi30v"
            ],

            "expected_boarding_stops": [
                "Marathahalli",
                "Corporation",
                "Central"
            ],

            "expected_destination_stops": [
                "Corporation",
                "Central",
                "MD Block"
            ]
        }
    ]

    passed = 0

    for index, test in enumerate(
        test_cases, start=1
    ):

        print(f"\nTEST {index}")
        print("=" * 60)

        print("Source: Marathahalli")

        print(
            "Destination:",
            test["destination"]
        )

        result = engine.find_journeys(

            source="Marathahalli",

            destination=test["destination"],

            departure_time="09:00",

            max_transfers=2,

            transfer_buffer_minutes=5
        )

        journeys = result["journeys"]

        if not journeys:

            print("Status: FAIL")

            print("No journeys returned.")

            continue

        journey = journeys[0]

        legs = journey["legs"]

        actual_buses = [
            leg["bus_number"]
            for leg in legs
        ]

        actual_trips = [
            leg["trip_id"]
            for leg in legs
        ]

        actual_boarding_stops = [
            leg["boarding_stop"]
            for leg in legs
        ]

        actual_destination_stops = [
            leg["destination_stop"]
            for leg in legs
        ]

        transfer_buffer_valid = all(

            legs[i]["departure_seconds"]
            - legs[i - 1]["arrival_seconds"]
            >= 300

            for i in range(1, len(legs))
        )

        chronological_times_valid = all(

            leg["arrival_seconds"]
            >= leg["departure_seconds"]

            for leg in legs
        )

        checks = {

            "Journey count":
                len(journeys) == 1,

            "Arrival time":
                journey["arrival_time"]
                == test["expected_arrival"],

            "Departure time":
                journey["departure_time"]
                == test["expected_departure"],

            "Transfer count":
                journey["transfers"]
                == test["expected_transfers"],

            "Bus numbers":
                actual_buses
                == test["expected_buses"],

            "Trip IDs":
                actual_trips
                == test["expected_trips"],

            "Boarding stops":
                actual_boarding_stops
                == test["expected_boarding_stops"],

            "Destination stops":
                actual_destination_stops
                == test["expected_destination_stops"],

            "Transfer buffer":
                transfer_buffer_valid,

            "Chronological times":
                chronological_times_valid
        }

        for name, success in checks.items():

            status = "PASS" if success else "FAIL"

            print(f"{name}: {status}")

        print(
            "\nArrival:",
            journey["arrival_time"]
        )

        print(
            "Transfers:",
            journey["transfers"]
        )

        print(
            "Buses:",
            actual_buses
        )

        print(
            "Trip IDs:",
            actual_trips
        )

        print(
            f"Search time: "
            f"{result['search_time']:.6f} seconds"
        )

        if all(checks.values()):

            passed += 1

            print("\nTEST STATUS: PASS")

        else:

            print("\nTEST STATUS: FAIL")

        del result, journeys, journey, legs

        gc.collect()

    print("\nCACHE PERFORMANCE SUMMARY")
    print("=" * 60)

    print(
        f"Initialization time: "
        f"{initialization_time:.3f} seconds"
    )

    print(
        f"Initial process memory: "
        f"{initial_memory:.2f} MB"
    )

    print(
        f"Loaded process memory: "
        f"{loaded_memory:.2f} MB"
    )

    print(
        f"Network memory increase: "
        f"{loaded_memory - initial_memory:.2f} MB"
    )

    print(
        f"Final process memory: "
        f"{get_memory_mb():.2f} MB"
    )

    print("\nTEST SUMMARY")
    print("=" * 60)

    print("Total tests:", len(test_cases))

    print("Passed:", passed)

    print("Failed:", len(test_cases) - passed)

    if passed == len(test_cases):

        print("\nAll cache routing tests passed.")

    else:

        raise AssertionError(
            "Cache routing validation failed."
        )


if __name__ == "__main__":

    run_tests()
