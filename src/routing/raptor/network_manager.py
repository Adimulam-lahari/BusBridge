
from datetime import date
from threading import Lock
from time import perf_counter

from src.routing.raptor.managed_network_cache import (
    ManagedNetworkCache
)

from src.routing.raptor.network_revision import (
    get_network_revision
)


class NetworkManager:

    def __init__(self):

        self.cache = ManagedNetworkCache()

        self.network = None

        self.service_date = None

        self.database_revision = None

        self.lock = Lock()

        self.memory_hits = 0

        self.memory_misses = 0

        self.network_loads = 0

    def get_network(self, service_date):

        service_date = date.fromisoformat(
            service_date
        ).isoformat()

        start = perf_counter()

        with self.lock:

            current_revision = (
                get_network_revision()
            )

            print("\nNETWORK MANAGER")
            print("=" * 55)

            print(
                "Requested service date:",
                service_date
            )

            print(
                "Current database revision:",
                current_revision
            )

            if (
                self.network is not None
                and self.service_date == service_date
                and self.database_revision
                == current_revision
            ):

                self.memory_hits += 1

                print("\nIN-MEMORY NETWORK HIT")

                print(
                    "Reusing existing transit network."
                )

                print(
                    f"Network retrieval time: "
                    f"{perf_counter() - start:.6f} seconds"
                )

                return self.network

            self.memory_misses += 1

            print("\nIN-MEMORY NETWORK MISS")

            if self.network is None:

                print(
                    "Reason: Network not initialized."
                )

            elif self.service_date != service_date:

                print(
                    "Reason: Service date changed."
                )

            else:

                print(
                    "Reason: Database revision changed."
                )

            # Release the manager's reference
            # to the previous network.

            self.network = None

            self.service_date = None

            self.database_revision = None

            network = self.cache.get_network(
                service_date
            )

            self.network = network

            self.service_date = service_date

            self.database_revision = (
                network.database_revision
            )

            self.network_loads += 1

            print(
                "\nNetwork stored in memory."
            )

            print(
                f"Network retrieval time: "
                f"{perf_counter() - start:.6f} seconds"
            )

            return self.network

    def get_statistics(self):

        with self.lock:

            total_requests = (
                self.memory_hits
                + self.memory_misses
            )

            hit_rate = (
                self.memory_hits
                / total_requests * 100
                if total_requests > 0
                else 0
            )

            return {
                "service_date": self.service_date,
                "database_revision": self.database_revision,
                "total_requests": total_requests,
                "memory_hits": self.memory_hits,
                "memory_misses": self.memory_misses,
                "network_loads": self.network_loads,
                "hit_rate": hit_rate
            }

    def display_statistics(self):

        stats = self.get_statistics()

        print("\nNETWORK MANAGER STATISTICS")
        print("=" * 55)

        print(
            "Service date:",
            stats["service_date"]
        )

        print(
            "Database revision:",
            stats["database_revision"]
        )

        print(
            "Total requests:",
            stats["total_requests"]
        )

        print(
            "Memory hits:",
            stats["memory_hits"]
        )

        print(
            "Memory misses:",
            stats["memory_misses"]
        )

        print(
            "Network loads:",
            stats["network_loads"]
        )

        print(
            f"Memory hit rate: "
            f"{stats['hit_rate']:.2f}%"
        )


def run_test():

    print(
        "\nBUSBRIDGE - IN-MEMORY NETWORK TEST"
    )

    print("=" * 55)

    manager = NetworkManager()

    service_date = "2026-12-07"

    first_network_id = None

    for request_number in range(1, 6):

        print(
            f"\nREQUEST {request_number}"
        )

        print("-" * 55)

        network = manager.get_network(
            service_date
        )

        print(
            "Network object ID:",
            id(network)
        )

        if first_network_id is None:

            first_network_id = id(network)

        else:

            assert id(network) == first_network_id, (
                "Network object was not reused."
            )

        print(
            f"Stops: {len(network.stops):,}"
        )

        print(
            f"Trips: {len(network.trips):,}"
        )

        print(
            "Network revision:",
            network.database_revision
        )

    manager.display_statistics()

    stats = manager.get_statistics()

    assert stats["total_requests"] == 5

    assert stats["memory_hits"] == 4

    assert stats["memory_misses"] == 1

    assert stats["network_loads"] == 1

    print(
        "\nIN-MEMORY NETWORK REUSE TEST: PASS"
    )


if __name__ == "__main__":

    run_test()
