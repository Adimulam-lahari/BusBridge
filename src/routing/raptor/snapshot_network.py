
from datetime import date
from time import perf_counter

from sqlalchemy import text

from src.db_connection import engine

from src.routing.raptor.transit_network import (
    TransitNetwork
)

from src.routing.raptor.network_revision import (
    get_network_revision
)


class SnapshotTransitNetwork(TransitNetwork):

    def __init__(self):

        super().__init__()

        self.database_revision = None

    def load(self, service_date):

        start = perf_counter()

        selected_date = date.fromisoformat(
            service_date
        )

        self.stops.clear()

        self.trips.clear()

        self.patterns.clear()

        self.stop_to_patterns.clear()

        self.total_stop_times = 0

        self.service_date = selected_date

        self.database_revision = None

        print("\nCONSISTENT SNAPSHOT LOADING")
        print("=" * 55)

        with engine.connect() as connection:

            connection = connection.execution_options(
                isolation_level="REPEATABLE READ"
            )

            with connection.begin():

                connection.execute(
                    text("SET TRANSACTION READ ONLY")
                )

                isolation_level = connection.execute(
                    text("SHOW transaction_isolation")
                ).scalar_one()

                snapshot_revision = get_network_revision(
                    connection
                )

                print(
                    "Transaction isolation:",
                    isolation_level
                )

                print(
                    "Snapshot revision:",
                    snapshot_revision
                )

                print("\nLoading bus stops...")

                stage_start = perf_counter()

                self.load_stops(connection)

                print(
                    f"Stops loaded: {len(self.stops):,}"
                )

                print(
                    f"Time: "
                    f"{perf_counter() - stage_start:.3f} seconds"
                )

                print("\nLoading active trips and stop times...")

                stage_start = perf_counter()

                self.load_trips(
                    connection,
                    selected_date
                )

                print(
                    f"Trips loaded: {len(self.trips):,}"
                )

                print(
                    f"Stop times loaded: "
                    f"{self.total_stop_times:,}"
                )

                print(
                    f"Time: "
                    f"{perf_counter() - stage_start:.3f} seconds"
                )

                final_snapshot_revision = (
                    get_network_revision(connection)
                )

                if (
                    snapshot_revision
                    != final_snapshot_revision
                ):

                    raise RuntimeError(
                        "Snapshot revision mismatch."
                    )

                print(
                    "\nSnapshot revision validation: PASS"
                )

        print("\nBuilding route patterns...")

        stage_start = perf_counter()

        self.build_route_patterns()

        print(
            f"Patterns created: "
            f"{len(self.patterns):,}"
        )

        print(
            f"Time: "
            f"{perf_counter() - stage_start:.3f} seconds"
        )

        print("\nBuilding stop-to-pattern index...")

        stage_start = perf_counter()

        self.build_stop_to_pattern_index()

        print(
            f"Indexed stops: "
            f"{len(self.stop_to_patterns):,}"
        )

        print(
            f"Time: "
            f"{perf_counter() - stage_start:.3f} seconds"
        )

        self.database_revision = snapshot_revision

        current_revision = get_network_revision()

        print("\nSNAPSHOT NETWORK SUMMARY")
        print("=" * 55)

        print(
            "Service date:",
            self.service_date
        )

        print(
            "Snapshot revision:",
            self.database_revision
        )

        print(
            "Current database revision:",
            current_revision
        )

        print(
            f"Total stops: {len(self.stops):,}"
        )

        print(
            f"Active trips: {len(self.trips):,}"
        )

        print(
            f"Stop times: {self.total_stop_times:,}"
        )

        print(
            f"Route patterns: {len(self.patterns):,}"
        )

        print(
            f"Indexed stops: "
            f"{len(self.stop_to_patterns):,}"
        )

        print(
            f"Total loading time: "
            f"{perf_counter() - start:.3f} seconds"
        )

        if current_revision == self.database_revision:

            print(
                "\nSnapshot freshness: PASS"
            )

        else:

            print(
                "\nWARNING: Database changed "
                "during network loading."
            )

            print(
                "The network is consistent "
                "but no longer current."
            )


if __name__ == "__main__":

    try:

        print("\nBUSBRIDGE - SNAPSHOT NETWORK")
        print("=" * 55)

        network = SnapshotTransitNetwork()

        network.load("2026-12-07")

    except (KeyboardInterrupt, EOFError):

        print("\nNetwork loading cancelled.")

    except Exception as error:

        print(f"\nSnapshot loading failed: {error}")

        raise
