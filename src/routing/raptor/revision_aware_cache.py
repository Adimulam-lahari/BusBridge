
import gc

from datetime import date
from time import perf_counter

from src.routing.raptor.network_cache import (
    NetworkCache,
    CACHE_DIRECTORY
)

from src.routing.raptor.network_revision import (
    get_network_revision
)

from src.routing.raptor.snapshot_network import (
    SnapshotTransitNetwork
)


REVISION_CACHE_VERSION = 2

MAX_BUILD_ATTEMPTS = 3


class RevisionAwareCache(NetworkCache):

    def __init__(self):

        super().__init__()

        self.database_revision = None

    def get_cache_path(self, service_date):

        selected_date = date.fromisoformat(
            service_date
        ).isoformat()

        if self.database_revision is None:

            raise RuntimeError(
                "Database revision has not been initialized."
            )

        filename = (
            f"network_"
            f"{selected_date}_"
            f"{self.feed_version}_"
            f"{self.feed_hash[:12]}_"
            f"rev{self.database_revision}_"
            f"v{REVISION_CACHE_VERSION}"
            f".jsonl.gz"
        )

        return CACHE_DIRECTORY / filename

    def write_record(self, file, record):

        if record.get("type") == "metadata":

            record = dict(record)

            record["database_revision"] = (
                self.database_revision
            )

            record["revision_cache_version"] = (
                REVISION_CACHE_VERSION
            )

        super().write_record(file, record)

    def validate_revision_metadata(
        self,
        service_date
    ):

        import gzip
        import json

        cache_path = self.get_cache_path(
            service_date
        )

        with gzip.open(
            cache_path,
            "rt",
            encoding="utf-8"
        ) as file:

            metadata = json.loads(
                file.readline()
            )

        if metadata.get("type") != "metadata":

            raise ValueError(
                "Invalid cache metadata."
            )

        if (
            metadata.get("database_revision")
            != self.database_revision
        ):

            raise ValueError(
                "Database revision mismatch."
            )

        if (
            metadata.get("revision_cache_version")
            != REVISION_CACHE_VERSION
        ):

            raise ValueError(
                "Revision cache version mismatch."
            )

    def load_network(self, service_date):

        self.database_revision = (
            get_network_revision()
        )

        self.validate_revision_metadata(
            service_date
        )

        network = super().load_network(
            service_date
        )

        network.database_revision = (
            self.database_revision
        )

        current_revision = get_network_revision()

        if (
            current_revision
            != network.database_revision
        ):

            del network

            raise ValueError(
                "Database changed during cache loading."
            )

        return network

    def get_network(
        self,
        service_date,
        force_rebuild=False
    ):

        service_date = date.fromisoformat(
            service_date
        ).isoformat()

        start = perf_counter()

        for attempt in range(
            1,
            MAX_BUILD_ATTEMPTS + 1
        ):

            print("\nCACHE INITIALIZATION")
            print("=" * 55)

            print(
                f"Attempt: "
                f"{attempt}/{MAX_BUILD_ATTEMPTS}"
            )

            self.database_revision = (
                get_network_revision()
            )

            print(
                "Current database revision:",
                self.database_revision
            )

            cache_path = self.get_cache_path(
                service_date
            )

            print(
                "Expected cache:",
                cache_path.name
            )

            if (
                cache_path.exists()
                and not force_rebuild
            ):

                try:

                    print("\nREVISION-AWARE CACHE HIT")

                    network = self.load_network(
                        service_date
                    )

                    print(
                        "\nCache revision validation: PASS"
                    )

                    print(
                        "Loaded revision:",
                        network.database_revision
                    )

                    print(
                        f"Total initialization time: "
                        f"{perf_counter() - start:.3f} seconds"
                    )

                    return network

                except (
                    OSError,
                    EOFError,
                    ValueError,
                    KeyError,
                    TypeError,
                    IndexError
                ) as error:

                    print(
                        f"Cache rejected: {error}"
                    )

                    gc.collect()

            else:

                print(
                    "\nCACHE MISS OR REBUILD REQUESTED"
                )

            print(
                "\nBuilding network from "
                "consistent PostgreSQL snapshot..."
            )

            network = SnapshotTransitNetwork()

            network.load(service_date)

            snapshot_revision = (
                network.database_revision
            )

            current_revision = (
                get_network_revision()
            )

            if (
                snapshot_revision
                != current_revision
            ):

                print(
                    "\nDatabase changed during loading."
                )

                print(
                    "Discarding outdated network."
                )

                del network

                gc.collect()

                continue

            self.database_revision = (
                snapshot_revision
            )

            print(
                "\nSaving cache for revision:",
                self.database_revision
            )

            self.save_network(network)

            current_revision = (
                get_network_revision()
            )

            if (
                current_revision
                != snapshot_revision
            ):

                print(
                    "\nDatabase changed during cache saving."
                )

                print(
                    "Retrying with latest revision."
                )

                del network

                gc.collect()

                continue

            print(
                "\nCache revision validation: PASS"
            )

            print(
                "Loaded revision:",
                network.database_revision
            )

            print(
                f"Total initialization time: "
                f"{perf_counter() - start:.3f} seconds"
            )

            return network

        raise RuntimeError(
            "Unable to initialize a current network. "
            "Database changed during repeated attempts."
        )


if __name__ == "__main__":

    try:

        print(
            "\nBUSBRIDGE - REVISION-AWARE NETWORK CACHE"
        )

        print("=" * 55)

        cache = RevisionAwareCache()

        print(
            "Feed version:",
            cache.feed_version
        )

        print(
            "Feed hash:",
            cache.feed_hash[:12]
        )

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
