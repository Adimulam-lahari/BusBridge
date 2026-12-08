
from datetime import date
from time import perf_counter

from src.routing.raptor.locked_network_cache import (
    LockedNetworkCache
)

from src.routing.raptor.revision_aware_cache import (
    RevisionAwareCache
)

from src.routing.raptor.cache_cleanup import (
    CacheCleanup
)

from src.routing.raptor.network_revision import (
    get_network_revision
)


class ManagedNetworkCache(LockedNetworkCache):

    def get_network(
        self,
        service_date,
        force_rebuild=False
    ):

        service_date = date.fromisoformat(
            service_date
        ).isoformat()

        start = perf_counter()

        with self.acquire_cache_lock(service_date):

            network = RevisionAwareCache.get_network(
                self,
                service_date,
                force_rebuild=force_rebuild
            )

            print("\nAUTOMATIC CACHE MANAGEMENT")
            print("=" * 55)

            current_revision = get_network_revision()

            if (
                network.database_revision
                != current_revision
            ):

                raise RuntimeError(
                    "Database revision changed "
                    "before cache cleanup."
                )

            try:

                cleanup = CacheCleanup()

                cleanup.cleanup(
                    service_date=service_date,
                    dry_run=False
                )

                print(
                    "\nAutomatic cleanup completed."
                )

            except Exception as error:

                print(
                    "\nAutomatic cleanup warning:",
                    error
                )

                print(
                    "Network initialization "
                    "will continue."
                )

            final_revision = get_network_revision()

            if (
                network.database_revision
                != final_revision
            ):

                raise RuntimeError(
                    "Database revision changed "
                    "during cache management."
                )

            print(
                "\nFinal revision validation: PASS"
            )

        print(
            f"\nTotal managed initialization time: "
            f"{perf_counter() - start:.3f} seconds"
        )

        return network


if __name__ == "__main__":

    print(
        "\nBUSBRIDGE - MANAGED NETWORK CACHE"
    )

    print("=" * 55)

    service_date = input(
        "Enter service date (YYYY-MM-DD): "
    ).strip()

    cache = ManagedNetworkCache()

    network = cache.get_network(
        service_date
    )

    print("\nFINAL NETWORK SUMMARY")
    print("=" * 55)

    print(
        "Service date:",
        network.service_date
    )

    print(
        "Database revision:",
        network.database_revision
    )

    print(
        f"Stops: {len(network.stops):,}"
    )

    print(
        f"Trips: {len(network.trips):,}"
    )

    print(
        f"Stop times: "
        f"{network.total_stop_times:,}"
    )

    print(
        f"Route patterns: "
        f"{len(network.patterns):,}"
    )

    print("\nNetwork is ready.")
