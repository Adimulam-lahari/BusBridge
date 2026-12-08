
def dominates(journey_a, journey_b):

    no_later_arrival = (
        journey_a["arrival_seconds"]
        <= journey_b["arrival_seconds"]
    )

    no_more_transfers = (
        journey_a["transfers"]
        <= journey_b["transfers"]
    )

    strictly_better = (
        journey_a["arrival_seconds"]
        < journey_b["arrival_seconds"]

        or

        journey_a["transfers"]
        < journey_b["transfers"]
    )

    return (
        no_later_arrival
        and no_more_transfers
        and strictly_better
    )


def filter_pareto_journeys(journeys):

    pareto_journeys = []

    for index, journey in enumerate(journeys):

        is_dominated = False

        for other_index, other in enumerate(journeys):

            if index == other_index:

                continue

            if dominates(other, journey):

                is_dominated = True

                break

        if not is_dominated:

            pareto_journeys.append(journey)

    pareto_journeys.sort(
        key=lambda journey: (
            journey["arrival_seconds"],
            journey["transfers"]
        )
    )

    return pareto_journeys


def run_tests():

    test_cases = [

        {
            "name": "Silk Board - direct journey dominates",

            "journeys": [
                {
                    "name": "Direct",
                    "arrival_seconds": 34166,
                    "transfers": 0
                },
                {
                    "name": "One transfer",
                    "arrival_seconds": 34480,
                    "transfers": 1
                },
                {
                    "name": "Two transfers",
                    "arrival_seconds": 34752,
                    "transfers": 2
                }
            ],

            "expected": ["Direct"]
        },

        {
            "name": "Shoolay Circle - one transfer dominates",

            "journeys": [
                {
                    "name": "One transfer",
                    "arrival_seconds": 34317,
                    "transfers": 1
                },
                {
                    "name": "Two transfers",
                    "arrival_seconds": 35813,
                    "transfers": 2
                }
            ],

            "expected": ["One transfer"]
        },

        {
            "name": "Faster connecting journey",

            "journeys": [
                {
                    "name": "Direct",
                    "arrival_seconds": 35400,
                    "transfers": 0
                },
                {
                    "name": "One transfer",
                    "arrival_seconds": 34500,
                    "transfers": 1
                },
                {
                    "name": "Two transfers",
                    "arrival_seconds": 36000,
                    "transfers": 2
                }
            ],

            "expected": [
                "One transfer",
                "Direct"
            ]
        },

        {
            "name": "MD Block - two transfers required",

            "journeys": [
                {
                    "name": "Two transfers",
                    "arrival_seconds": 35813,
                    "transfers": 2
                }
            ],

            "expected": ["Two transfers"]
        },

        {
            "name": "Same arrival - fewer transfers wins",

            "journeys": [
                {
                    "name": "Direct",
                    "arrival_seconds": 34200,
                    "transfers": 0
                },
                {
                    "name": "One transfer",
                    "arrival_seconds": 34200,
                    "transfers": 1
                }
            ],

            "expected": ["Direct"]
        },

        {
            "name": "Empty journey list",

            "journeys": [],

            "expected": []
        },

        {
            "name": "Equal journeys remain available",

            "journeys": [
                {
                    "name": "Bus A",
                    "arrival_seconds": 34200,
                    "transfers": 0
                },
                {
                    "name": "Bus B",
                    "arrival_seconds": 34200,
                    "transfers": 0
                }
            ],

            "expected": ["Bus A", "Bus B"]
        }
    ]

    passed = 0

    print("\nBUSBRIDGE - PARETO FILTER TESTS")
    print("=" * 55)

    for index, test in enumerate(test_cases, start=1):

        result = filter_pareto_journeys(
            test["journeys"]
        )

        actual = [
            journey["name"]
            for journey in result
        ]

        success = actual == test["expected"]

        print(f"\nTEST {index}")
        print("-" * 40)

        print("Scenario:", test["name"])

        print(
            "Original journeys:",
            len(test["journeys"])
        )

        print(
            "Retained journeys:",
            len(result)
        )

        print("Expected:", test["expected"])

        print("Actual:", actual)

        if success:

            passed += 1

            print("Status: PASS")

        else:

            print("Status: FAIL")

    print("\nTEST SUMMARY")
    print("=" * 55)

    print("Total tests:", len(test_cases))

    print("Passed:", passed)

    print("Failed:", len(test_cases) - passed)

    if passed == len(test_cases):

        print("\nAll Pareto filter tests passed.")

    else:

        raise AssertionError(
            "Some Pareto filter tests failed."
        )


if __name__ == "__main__":

    run_tests()
