
from datetime import date
from time import perf_counter
from contextlib import contextmanager

from filelock import FileLock, Timeout

from src.routing.raptor.network_cache import (
    CACHE_DIRECTORY
)

from src.routing.raptor.revision_aware_cache import (
    RevisionAwareCache
)


LOCK_TIMEOUT_SECONDS = 900


class LockedNetworkCache(RevisionAwareCache):

    def get_lock_path(self, service_date):

        service_date = date.fromisoformat(
            service_date
        ).isoformat()

        filename = (
            f"network_{service_date}_"
            f"{self.feed_version}_"
            f"{self.feed_hash[:12]}.lock"
        )

        return CACHE_DIRECTORY / filename

    @contextmanager
    def acquire_cache_lock(self, service_date):

        lock_path = self.get_lock_path(
            service_date
        )

        lock = FileLock(
            str(lock_path),
            timeout=LOCK_TIMEOUT_SECONDS
        )

        start = perf_counter()

        print("\nCACHE LOCK INITIALIZATION")
        print("=" * 55)

        print("Lock file:", lock_path.name)

        print(
            "Lock timeout:",
            LOCK_TIMEOUT_SECONDS,
            "seconds"
        )

        print("\nWaiting for cache lock...")

        try:

            lock.acquire()

        except Timeout as error:

            raise RuntimeError(
                "Unable to acquire cache lock "
                "within the configured timeout."
            ) from error

        try:

            print("Cache lock acquired.")

            print(
                f"Lock waiting time: "
                f"{perf_counter() - start:.3f} seconds"
            )

            yield

        finally:

            lock.release()

            print("\nCache lock released.")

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

            network = super().get_network(
                service_date,
                force_rebuild=force_rebuild
            )

        print(
            f"Total protected initialization time: "
            f"{perf_counter() - start:.3f} seconds"
        )

        return network


if __name__ == "__main__":

    try:

        print(
            "\nBUSBRIDGE - LOCKED NETWORK CACHE"
        )

        print("=" * 55)

        cache = LockedNetworkCache()

        network = cache.get_network(
            "2026-12-07"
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

    except (KeyboardInterrupt, EOFError):

        print("\nCache operation cancelled.")

    except Exception as error:

        print(f"\nCache operation failed: {error}")

        raise
