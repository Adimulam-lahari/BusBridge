
from datetime import datetime
from time import perf_counter

from src.routing.direct_routes import find_direct_routes
from src.routing.connecting_routes import find_connecting_routes

from src.routing.journey_grouping import (
    group_direct_routes,
    group_connecting_routes
)


def time_to_seconds(value):

    hours, minutes, seconds = map(
        int, value.split(":")
    )

    return hours * 3600 + minutes * 60 + seconds


def normalize_boarding_options(route):

    options = []

    for option in route["boarding_options"]:

        normalized_option = {
            **option,
            "waiting_minutes": float(
                option["waiting_minutes"]
            ),
            "duration_minutes": float(
                option["duration_minutes"]
            )
        }

        options.append(normalized_option)

    return options


def normalize_direct_route(route):

    return {
        "journey_type": "Direct",

        "boarding_stop_id": route["boarding_stop_id"],
        "destination_stop_id": route["destination_stop_id"],

        "boarding_stop": route["boarding_stop"],
        "destination_stop": route["destination_stop"],

        "departure_time": route["departure_time"],
        "arrival_time": route["arrival_time"],

        "arrival_seconds": route["arrival_seconds"],

        "initial_waiting_minutes": float(
            route["waiting_minutes"]
        ),

        "transfer_waiting_minutes": 0.0,

        "travel_minutes": float(
            route["duration_minutes"]
        ),

        "total_journey_minutes": float(
            route["total_journey_minutes"]
        ),

        "transfers": 0,

        "boarding_option_count": route[
            "boarding_option_count"
        ],

        "boarding_options": normalize_boarding_options(
            route
        ),

        "legs": [
            {
                "bus": route["route_short_name"],
                "trip_id": route["trip_id"],

                "boarding_stop": route["boarding_stop"],
                "destination_stop": route["destination_stop"],

                "departure_time": route["departure_time"],
                "arrival_time": route["arrival_time"],

                "duration_minutes": float(
                    route["duration_minutes"]
                ),

                "intermediate_stops": route[
                    "intermediate_stops"
                ]
            }
        ]
    }


def normalize_connecting_route(route):

    return {
        "journey_type": "Connecting",

        "boarding_stop_id": route["boarding_stop_id"],
        "destination_stop_id": route["destination_stop_id"],

        "boarding_stop": route["boarding_stop"],
        "destination_stop": route["destination_stop"],

        "departure_time": route["first_departure"],
        "arrival_time": route["second_arrival"],

        "arrival_seconds": time_to_seconds(
            route["second_arrival"]
        ),

        "initial_waiting_minutes": float(
            route["initial_waiting_minutes"]
        ),

        "transfer_waiting_minutes": float(
            route["transfer_waiting_minutes"]
        ),

        "travel_minutes": round(
            float(route["first_bus_minutes"])
            + float(route["second_bus_minutes"]),
            2
        ),

        "total_journey_minutes": float(
            route["total_journey_minutes"]
        ),

        "transfers": 1,

        "transfer_stop": route["transfer_stop"],
        "transfer_stop_id": route["transfer_stop_id"],

        "boarding_option_count": route[
            "boarding_option_count"
        ],

        "boarding_options": normalize_boarding_options(
            route
        ),

        "legs": [
            {
                "bus": route["first_bus"],
                "trip_id": route["first_trip_id"],

                "boarding_stop": route["boarding_stop"],
                "destination_stop": route["transfer_stop"],

                "departure_time": route["first_departure"],
                "arrival_time": route["first_arrival"],

                "duration_minutes": float(
                    route["first_bus_minutes"]
                )
            },

            {
                "bus": route["second_bus"],
                "trip_id": route["second_trip_id"],

                "boarding_stop": route["transfer_stop"],
                "destination_stop": route["destination_stop"],

                "departure_time": route["second_departure"],
                "arrival_time": route["second_arrival"],

                "duration_minutes": float(
                    route["second_bus_minutes"]
                )
            }
        ]
    }


def plan_journey(
    source,
    destination,
    journey_date,
    departure_time,
    limit=10
):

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

    if not isinstance(limit, int) or limit <= 0:

        raise ValueError(
            "Limit must be a positive integer."
        )

    datetime.strptime(
        journey_date, "%Y-%m-%d"
    )

    datetime.strptime(
        departure_time, "%H:%M"
    )

    start = perf_counter()

    candidate_limit = max(20, limit)

    # STEP 1: Search direct journeys

    direct_start = perf_counter()

    direct_routes = find_direct_routes(
        source,
        destination,
        journey_date,
        departure_time,
        limit=candidate_limit
    )

    direct_search_time = (
        perf_counter() - direct_start
    )

    # STEP 2: Search connecting journeys

    connecting_start = perf_counter()

    connecting_routes = find_connecting_routes(
        source,
        destination,
        journey_date,
        departure_time,
        limit=candidate_limit
    )

    connecting_search_time = (
        perf_counter() - connecting_start
    )

    # STEP 3: Group related journeys

    grouping_start = perf_counter()

    grouped_direct = group_direct_routes(
        direct_routes
    )

    grouped_connecting = group_connecting_routes(
        connecting_routes
    )

    grouping_time = (
        perf_counter() - grouping_start
    )

    # STEP 4: Normalize grouped journeys

    journeys = []

    for route in grouped_direct:

        journeys.append(
            normalize_direct_route(route)
        )

    for route in grouped_connecting:

        journeys.append(
            normalize_connecting_route(route)
        )

    # STEP 5: Rank all journeys

    journeys.sort(
        key=lambda journey: (
            journey["arrival_seconds"],
            journey["transfers"],
            journey["transfer_waiting_minutes"],
            journey["initial_waiting_minutes"]
        )
    )

    # STEP 6: Calculate grouping statistics

    total_candidates = (
        len(direct_routes)
        + len(connecting_routes)
    )

    total_grouped = len(journeys)

    removed_candidates = (
        total_candidates - total_grouped
    )

    reduction_percentage = 0.0

    if total_candidates > 0:

        reduction_percentage = round(
            (
                removed_candidates
                / total_candidates
            ) * 100,
            2
        )

    # STEP 7: Return the best journeys

    recommended_journeys = journeys[:limit]

    total_search_time = (
        perf_counter() - start
    )

    return {
        "source": source,
        "destination": destination,
        "journey_date": journey_date,
        "departure_time": departure_time,

        "direct_routes_found": len(
            direct_routes
        ),

        "connecting_routes_found": len(
            connecting_routes
        ),

        "total_candidates": total_candidates,

        "grouped_direct_routes": len(
            grouped_direct
        ),

        "grouped_connecting_routes": len(
            grouped_connecting
        ),

        "total_grouped_journeys": total_grouped,

        "merged_candidates": removed_candidates,

        "reduction_percentage": reduction_percentage,

        "recommended_journeys": recommended_journeys,

        "direct_search_time": round(
            direct_search_time, 3
        ),

        "connecting_search_time": round(
            connecting_search_time, 3
        ),

        "grouping_time": round(
            grouping_time, 6
        ),

        "total_search_time": round(
            total_search_time, 3
        )
    }


def display_results(result):

    print("\n" + "=" * 55)
    print("BUSBRIDGE - JOURNEY RECOMMENDATIONS")
    print("=" * 55)

    print(f"Source: {result['source']}")
    print(f"Destination: {result['destination']}")
    print(f"Date: {result['journey_date']}")
    print(f"Requested time: {result['departure_time']}")

    print("\nSEARCH SUMMARY")
    print("-" * 55)

    print(
        f"Direct candidates: "
        f"{result['direct_routes_found']}"
    )

    print(
        f"Connecting candidates: "
        f"{result['connecting_routes_found']}"
    )

    print(
        f"Total candidates: "
        f"{result['total_candidates']}"
    )

    print("\nGROUPING SUMMARY")
    print("-" * 55)

    print(
        f"Grouped direct journeys: "
        f"{result['grouped_direct_routes']}"
    )

    print(
        f"Grouped connecting journeys: "
        f"{result['grouped_connecting_routes']}"
    )

    print(
        f"Total grouped journeys: "
        f"{result['total_grouped_journeys']}"
    )

    print(
        f"Merged candidates: "
        f"{result['merged_candidates']}"
    )

    print(
        f"Recommendation reduction: "
        f"{result['reduction_percentage']:.2f}%"
    )

    print("\nPERFORMANCE SUMMARY")
    print("-" * 55)

    print(
        f"Direct search time: "
        f"{result['direct_search_time']} seconds"
    )

    print(
        f"Connecting search time: "
        f"{result['connecting_search_time']} seconds"
    )

    print(
        f"Grouping time: "
        f"{result['grouping_time']:.6f} seconds"
    )

    print(
        f"Total search time: "
        f"{result['total_search_time']} seconds"
    )

    journeys = result["recommended_journeys"]

    if not journeys:

        print("\nNo journeys found.")
        return

    print(
        f"\nRecommended journeys: {len(journeys)}"
    )

    for index, journey in enumerate(journeys, 1):

        print("\n" + "=" * 55)

        if index == 1:

            print("OPTION 1 - RECOMMENDED")

        else:

            print(f"OPTION {index}")

        print("=" * 55)

        print(f"Journey type: {journey['journey_type']}")
        print(f"Transfers: {journey['transfers']}")

        print(
            f"Default boarding stop: "
            f"{journey['boarding_stop']}"
        )

        print(
            f"Destination: "
            f"{journey['destination_stop']}"
        )

        print(f"Departure: {journey['departure_time']}")
        print(f"Arrival: {journey['arrival_time']}")

        print(
            f"Initial waiting: "
            f"{journey['initial_waiting_minutes']:.2f} min"
        )

        print(
            f"Total bus travel: "
            f"{journey['travel_minutes']:.2f} min"
        )

        print(
            f"Total journey: "
            f"{journey['total_journey_minutes']:.2f} min"
        )

        # Display alternative boarding stops

        print("\nAVAILABLE BOARDING OPTIONS")
        print("-" * 35)

        print(
            f"Boarding options: "
            f"{journey['boarding_option_count']}"
        )

        for option_number, option in enumerate(
            journey["boarding_options"], 1
        ):

            print(
                f"\nBoarding option {option_number}"
            )

            print(
                f"Stop: {option['boarding_stop']}"
            )

            print(
                f"Departure: {option['departure_time']}"
            )

            print(
                f"Waiting: "
                f"{option['waiting_minutes']:.2f} min"
            )

            if journey["transfers"] == 0:

                print(
                    f"Bus travel: "
                    f"{option['duration_minutes']:.2f} min"
                )

            else:

                print(
                    f"First bus travel: "
                    f"{option['duration_minutes']:.2f} min"
                )

            if "intermediate_stops" in option:

                print(
                    f"Intermediate stops: "
                    f"{option['intermediate_stops']}"
                )

        # Display default journey legs

        print("\nDEFAULT JOURNEY DETAILS")

        for leg_number, leg in enumerate(
            journey["legs"], 1
        ):

            print(f"\nLEG {leg_number}")
            print("-" * 35)

            print(f"Bus: {leg['bus']}")
            print(f"Board at: {leg['boarding_stop']}")
            print(f"Departure: {leg['departure_time']}")
            print(f"Get off at: {leg['destination_stop']}")
            print(f"Arrival: {leg['arrival_time']}")

            print(
                f"Travel time: "
                f"{leg['duration_minutes']:.2f} min"
            )

            if "intermediate_stops" in leg:

                print(
                    f"Intermediate stops: "
                    f"{leg['intermediate_stops']}"
                )

            if leg_number < len(journey["legs"]):

                print("\nCHANGE BUS")

                print(
                    f"Transfer stop: "
                    f"{journey['transfer_stop']}"
                )

                print(
                    f"Transfer waiting: "
                    f"{journey['transfer_waiting_minutes']:.2f} min"
                )


if __name__ == "__main__":

    print("\nWELCOME TO BUSBRIDGE")
    print("=" * 55)

    source = input(
        "Enter source: "
    ).strip()

    destination = input(
        "Enter destination: "
    ).strip()

    journey_date = input(
        "Enter date (YYYY-MM-DD): "
    ).strip()

    departure_time = input(
        "Enter time (HH:MM): "
    ).strip()

    try:

        result = plan_journey(
            source,
            destination,
            journey_date,
            departure_time
        )

        display_results(result)

    except ValueError as error:

        print(f"\nInvalid input: {error}")

    except Exception as error:

        print(f"\nJourney search failed: {error}")
