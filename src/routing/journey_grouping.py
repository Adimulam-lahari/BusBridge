
from src.routing.direct_routes import find_direct_routes
from src.routing.connecting_routes import find_connecting_routes


def group_direct_routes(routes):

    grouped_routes = {}

    for route in routes:

        key = (
            route["trip_id"],
            route["destination_stop_id"],
            route["arrival_time"]
        )

        boarding_option = {
            "boarding_stop_id": route["boarding_stop_id"],
            "boarding_stop": route["boarding_stop"],
            "departure_time": route["departure_time"],
            "waiting_minutes": route["waiting_minutes"],
            "duration_minutes": route["duration_minutes"],
            "intermediate_stops": route["intermediate_stops"]
        }

        if key not in grouped_routes:

            grouped_routes[key] = {
                **route,
                "boarding_options": []
            }

        if boarding_option not in grouped_routes[key]["boarding_options"]:

            grouped_routes[key]["boarding_options"].append(
                boarding_option
            )

    results = list(grouped_routes.values())

    for route in results:

        route["boarding_options"].sort(
            key=lambda option: option["departure_time"]
        )

        route["boarding_option_count"] = len(
            route["boarding_options"]
        )

    results.sort(
        key=lambda route: (
            route["total_journey_minutes"],
            route["departure_seconds"],
            route["trip_id"]
        )
    )

    return results


def group_connecting_routes(journeys):

    grouped_journeys = {}

    for journey in journeys:

        key = (
            journey["first_trip_id"],
            journey["second_trip_id"],
            journey["transfer_stop_id"],
            journey["destination_stop_id"],
            journey["first_arrival"],
            journey["second_departure"],
            journey["second_arrival"]
        )

        boarding_option = {
            "boarding_stop_id": journey["boarding_stop_id"],
            "boarding_stop": journey["boarding_stop"],
            "departure_time": journey["first_departure"],
            "waiting_minutes": journey["initial_waiting_minutes"],
            "duration_minutes": journey["first_bus_minutes"]
        }

        if key not in grouped_journeys:

            grouped_journeys[key] = {
                **journey,
                "boarding_options": []
            }

        if boarding_option not in grouped_journeys[key]["boarding_options"]:

            grouped_journeys[key]["boarding_options"].append(
                boarding_option
            )

    results = list(grouped_journeys.values())

    for journey in results:

        journey["boarding_options"].sort(
            key=lambda option: option["departure_time"]
        )

        journey["boarding_option_count"] = len(
            journey["boarding_options"]
        )

    results.sort(
        key=lambda journey: (
            journey["total_journey_minutes"],
            journey["transfer_waiting_minutes"],
            journey["first_departure"]
        )
    )

    return results


if __name__ == "__main__":

    print("\nBUSBRIDGE - JOURNEY GROUPING")
    print("=" * 55)

    source = input("Enter source: ").strip()
    destination = input("Enter destination: ").strip()
    travel_date = input("Enter date (YYYY-MM-DD): ").strip()
    departure_time = input("Enter time (HH:MM): ").strip()

    try:

        direct_routes = find_direct_routes(
            source,
            destination,
            travel_date,
            departure_time
        )

        connecting_routes = find_connecting_routes(
            source,
            destination,
            travel_date,
            departure_time
        )

        grouped_direct = group_direct_routes(
            direct_routes
        )

        grouped_connecting = group_connecting_routes(
            connecting_routes
        )

        print("\nGROUPING SUMMARY")
        print("=" * 55)

        print("Original direct candidates:", len(direct_routes))
        print("Grouped direct journeys:", len(grouped_direct))

        print(
            "Original connecting candidates:",
            len(connecting_routes)
        )

        print(
            "Grouped connecting journeys:",
            len(grouped_connecting)
        )

        original_total = (
            len(direct_routes) + len(connecting_routes)
        )

        grouped_total = (
            len(grouped_direct) + len(grouped_connecting)
        )

        print("Original total:", original_total)
        print("Grouped total:", grouped_total)

        if original_total > 0:

            reduction = (
                (original_total - grouped_total)
                / original_total
            ) * 100

            print(f"Recommendation reduction: {reduction:.2f}%")

        print("\nDIRECT JOURNEYS")
        print("=" * 55)

        for index, route in enumerate(grouped_direct, 1):

            print("\n" + "-" * 55)

            print(f"OPTION {index}")
            print("Bus:", route["route_short_name"])
            print("Trip ID:", route["trip_id"])
            print("Destination:", route["destination_stop"])
            print("Arrival:", route["arrival_time"])
            print("Total journey:", route["total_journey_minutes"], "min")
            print("Transfers: 0")

            print(
                "Boarding options:",
                route["boarding_option_count"]
            )

            for option in route["boarding_options"]:

                print(
                    f"  - {option['boarding_stop']}"
                    f" | Departure: {option['departure_time']}"
                    f" | Waiting: {option['waiting_minutes']} min"
                )

        print("\nCONNECTING JOURNEYS")
        print("=" * 55)

        for index, journey in enumerate(grouped_connecting, 1):

            print("\n" + "-" * 55)

            print(f"OPTION {index}")

            print("First bus:", journey["first_bus"])
            print("Second bus:", journey["second_bus"])
            print("Transfer stop:", journey["transfer_stop"])

            print(
                "Transfer waiting:",
                journey["transfer_waiting_minutes"],
                "min"
            )

            print("Destination:", journey["destination_stop"])
            print("Arrival:", journey["second_arrival"])

            print(
                "Total journey:",
                journey["total_journey_minutes"],
                "min"
            )

            print("Transfers: 1")

            print(
                "Boarding options:",
                journey["boarding_option_count"]
            )

            for option in journey["boarding_options"]:

                print(
                    f"  - {option['boarding_stop']}"
                    f" | Departure: {option['departure_time']}"
                    f" | Waiting: {option['waiting_minutes']} min"
                )

    except Exception as error:

        print(f"\nJourney grouping failed: {error}")
