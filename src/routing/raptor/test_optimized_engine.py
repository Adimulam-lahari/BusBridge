
from src.routing.raptor.transit_network import (
    TransitNetwork,
    Trip,
    StopTime
)

from src.routing.raptor.optimized_engine import (
    OptimizedRaptorEngine
)


def to_seconds(value):

    hours, minutes = map(int, value.split(":"))

    return hours * 3600 + minutes * 60


def create_network(trip_definitions):

    network = TransitNetwork()

    for trip_id, bus_number, schedule in trip_definitions:

        stop_times = []

        for index, (stop_id, time) in enumerate(
            schedule, start=1
        ):

            network.stops[stop_id] = {
                "stop_id": stop_id,
                "stop_name": stop_id
            }

            seconds = to_seconds(time)

            stop_times.append(
                StopTime(
                    stop_id=stop_id,
                    stop_sequence=index,
                    arrival_seconds=seconds,
                    departure_seconds=seconds,
                    pickup_type=0,
                    drop_off_type=0
                )
            )

        network.trips[trip_id] = Trip(
            trip_id=trip_id,
            route_id=bus_number,
            bus_number=bus_number,
            stop_times=stop_times
        )

    network.build_route_patterns()

    network.build_stop_to_pattern_index()

    return network


def run_test(
    name,
    trips,
    expected,
    max_transfers=2
):

    network = create_network(trips)

    engine = OptimizedRaptorEngine(network)

    result = engine.find_journeys(
        source="SOURCE",
        destination="DESTINATION",
        departure_time="09:00",
        max_transfers=max_transfers,
        transfer_buffer_minutes=5
    )

    actual = [
        (
            journey["arrival_time"],
            journey["transfers"]
        )
        for journey in result["journeys"]
    ]

    print("\n" + name)
    print("-" * 55)

    print("Expected:", expected)
    print("Actual:  ", actual)

    if actual == expected:

        print("Status: PASS")

        return True

    print("Status: FAIL")

    return False


def run_tests():

    print("\nBUSBRIDGE - INDEPENDENT ROUTING TESTS")
    print("=" * 55)

    results = []

    # Test 1: Direct journey.

    results.append(
        run_test(
            "TEST 1 - Direct journey",

            [
                (
                    "T1", "BUS-1",
                    [
                        ("SOURCE", "09:05"),
                        ("DESTINATION", "09:30")
                    ]
                )
            ],

            [("09:30:00", 0)]
        )
    )

    # Test 2: One transfer required.

    results.append(
        run_test(
            "TEST 2 - One transfer required",

            [
                (
                    "T1", "BUS-1",
                    [
                        ("SOURCE", "09:00"),
                        ("A", "09:15")
                    ]
                ),
                (
                    "T2", "BUS-2",
                    [
                        ("A", "09:20"),
                        ("DESTINATION", "09:35")
                    ]
                )
            ],

            [("09:35:00", 1)]
        )
    )

    # Test 3: Two transfers required.

    results.append(
        run_test(
            "TEST 3 - Two transfers required",

            [
                (
                    "T1", "BUS-1",
                    [
                        ("SOURCE", "09:00"),
                        ("A", "09:10")
                    ]
                ),
                (
                    "T2", "BUS-2",
                    [
                        ("A", "09:15"),
                        ("B", "09:25")
                    ]
                ),
                (
                    "T3", "BUS-3",
                    [
                        ("B", "09:30"),
                        ("DESTINATION", "09:40")
                    ]
                )
            ],

            [("09:40:00", 2)]
        )
    )

    # Test 4: Insufficient transfer time.

    results.append(
        run_test(
            "TEST 4 - Insufficient transfer time",

            [
                (
                    "T1", "BUS-1",
                    [
                        ("SOURCE", "09:00"),
                        ("A", "09:15")
                    ]
                ),
                (
                    "T2", "BUS-2",
                    [
                        ("A", "09:18"),
                        ("DESTINATION", "09:30")
                    ]
                )
            ],

            []
        )
    )

    # Test 5: Faster connecting journey.

    results.append(
        run_test(
            "TEST 5 - Faster connecting journey",

            [
                (
                    "T1", "DIRECT",
                    [
                        ("SOURCE", "09:00"),
                        ("DESTINATION", "10:00")
                    ]
                ),
                (
                    "T2", "BUS-2",
                    [
                        ("SOURCE", "09:00"),
                        ("A", "09:10")
                    ]
                ),
                (
                    "T3", "BUS-3",
                    [
                        ("A", "09:15"),
                        ("DESTINATION", "09:30")
                    ]
                )
            ],

            [
                ("09:30:00", 1),
                ("10:00:00", 0)
            ]
        )
    )

    # Test 6: Dominated connecting journey.

    results.append(
        run_test(
            "TEST 6 - Dominated connecting journey",

            [
                (
                    "T1", "DIRECT",
                    [
                        ("SOURCE", "09:00"),
                        ("DESTINATION", "09:20")
                    ]
                ),
                (
                    "T2", "BUS-2",
                    [
                        ("SOURCE", "09:00"),
                        ("A", "09:15")
                    ]
                ),
                (
                    "T3", "BUS-3",
                    [
                        ("A", "09:20"),
                        ("DESTINATION", "09:40")
                    ]
                )
            ],

            [("09:20:00", 0)]
        )
    )

    # Test 7: Maximum transfer limit.

    results.append(
        run_test(
            "TEST 7 - Maximum transfer limit",

            [
                (
                    "T1", "BUS-1",
                    [
                        ("SOURCE", "09:00"),
                        ("A", "09:10")
                    ]
                ),
                (
                    "T2", "BUS-2",
                    [
                        ("A", "09:15"),
                        ("B", "09:25")
                    ]
                ),
                (
                    "T3", "BUS-3",
                    [
                        ("B", "09:30"),
                        ("DESTINATION", "09:40")
                    ]
                )
            ],

            [],

            max_transfers=1
        )
    )

    # Test 8: Later departure arrives earlier.

    results.append(
        run_test(
            "TEST 8 - Overtaking trips",

            [
                (
                    "T1", "BUS-1",
                    [
                        ("SOURCE", "09:00"),
                        ("DESTINATION", "09:50")
                    ]
                ),
                (
                    "T2", "BUS-1",
                    [
                        ("SOURCE", "09:10"),
                        ("DESTINATION", "09:30")
                    ]
                )
            ],

            [("09:30:00", 0)]
        )
    )

    # Test 9: Journey crosses midnight.

    results.append(
        run_test(
            "TEST 9 - Overnight journey",

            [
                (
                    "T1", "BUS-1",
                    [
                        ("SOURCE", "23:50"),
                        ("DESTINATION", "24:30")
                    ]
                )
            ],

            [("24:30:00", 0)]
        )
    )

    # Test 10: Earlier intermediate arrival
    # enables a faster onward journey.

    results.append(
        run_test(
            "TEST 10 - Improved intermediate arrival",

            [
                (
                    "T1", "SLOW",
                    [
                        ("SOURCE", "09:00"),
                        ("A", "09:40")
                    ]
                ),
                (
                    "T2", "FAST-1",
                    [
                        ("SOURCE", "09:00"),
                        ("B", "09:05")
                    ]
                ),
                (
                    "T3", "FAST-2",
                    [
                        ("B", "09:10"),
                        ("A", "09:20")
                    ]
                ),
                (
                    "T4", "ONWARD",
                    [
                        ("A", "09:25"),
                        ("DESTINATION", "09:35")
                    ]
                )
            ],

            [("09:35:00", 2)]
        )
    )

    passed = sum(results)

    print("\nTEST SUMMARY")
    print("=" * 55)

    print("Total tests:", len(results))
    print("Passed:", passed)
    print("Failed:", len(results) - passed)

    if all(results):

        print("\nAll independent routing tests passed.")

    else:

        raise AssertionError(
            "Some routing tests failed."
        )


if __name__ == "__main__":

    run_tests()
