
import csv
import gc
import gzip
import json
import os
import hashlib

from pathlib import Path
from datetime import date
from time import perf_counter

from src.routing.raptor.transit_network import (
    TransitNetwork,
    Trip,
    StopTime
)


CACHE_DIRECTORY = Path(r"D:\BusBridge\cache")

CACHE_FORMAT_VERSION = 1

PROJECT_ROOT = Path(__file__).resolve().parents[3]

FEED_INFO_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "gtfs"
    / "feed_info.txt"
)

FEED_ZIP_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "bengaluru.zip"
)


def get_feed_version():

    with FEED_INFO_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        feed_info = next(reader)

        return feed_info["feed_version"]


def get_feed_hash():

    sha256 = hashlib.sha256()

    with FEED_ZIP_PATH.open("rb") as file:

        while True:

            chunk = file.read(1024 * 1024)

            if not chunk:

                break

            sha256.update(chunk)

    return sha256.hexdigest()


class NetworkCache:

    def __init__(self):

        CACHE_DIRECTORY.mkdir(
            parents=True,
            exist_ok=True
        )

        self.feed_version = get_feed_version()

        self.feed_hash = get_feed_hash()

    def get_cache_path(self, service_date):

        selected_date = date.fromisoformat(
            service_date
        ).isoformat()

        filename = (
            f"network_"
            f"{selected_date}_"
            f"{self.feed_version}_"
            f"{self.feed_hash[:12]}_"
            f"v{CACHE_FORMAT_VERSION}"
            f".jsonl.gz"
        )

        return CACHE_DIRECTORY / filename

    def write_record(self, file, record):

        file.write(
            json.dumps(
                record,
                ensure_ascii=False,
                separators=(",", ":")
            )
        )

        file.write("\n")

    def save_network(self, network):

        start = perf_counter()

        service_date = (
            network.service_date.isoformat()
        )

        cache_path = self.get_cache_path(
            service_date
        )

        temporary_path = cache_path.with_suffix(
            ".gz.tmp"
        )

        print("\nSAVING NETWORK CACHE")
        print("=" * 55)

        print("Cache location:", cache_path)

        try:

            with gzip.open(
                temporary_path,
                "wt",
                encoding="utf-8",
                compresslevel=3
            ) as file:

                metadata = {

                    "type": "metadata",

                    "cache_format_version":
                        CACHE_FORMAT_VERSION,

                    "feed_version":
                        self.feed_version,

                    "feed_hash":
                        self.feed_hash,

                    "service_date":
                        service_date,

                    "total_stops":
                        len(network.stops),

                    "total_trips":
                        len(network.trips),

                    "total_stop_times":
                        network.total_stop_times,

                    "total_patterns":
                        len(network.patterns),

                    "indexed_stops":
                        len(network.stop_to_patterns)
                }

                self.write_record(
                    file,
                    metadata
                )

                # Save stops individually.

                for stop in network.stops.values():

                    self.write_record(
                        file,
                        {
                            "type": "stop",
                            "stop_id": stop["stop_id"],
                            "stop_name": stop["stop_name"]
                        }
                    )

                # Save one trip at a time.

                for index, trip in enumerate(
                    network.trips.values(),
                    start=1
                ):

                    stop_times = [

                        [
                            item.stop_id,
                            item.stop_sequence,
                            item.arrival_seconds,
                            item.departure_seconds,
                            item.pickup_type,
                            item.drop_off_type
                        ]

                        for item in trip.stop_times
                    ]

                    record = {

                        "type": "trip",

                        "trip_id": trip.trip_id,

                        "route_id": trip.route_id,

                        "bus_number": trip.bus_number,

                        "stop_times": stop_times
                    }

                    self.write_record(
                        file,
                        record
                    )

                    if index % 10000 == 0:

                        print(
                            f"Saved trips: {index:,}",
                            flush=True
                        )

            # Replace the final cache only after
            # writing has completed successfully.

            os.replace(
                temporary_path,
                cache_path
            )

        finally:

            if temporary_path.exists():

                temporary_path.unlink()

        size_mb = (
            cache_path.stat().st_size
            / (1024 ** 2)
        )

        print("\nCache saved successfully.")

        print(
            f"Cache size: {size_mb:.2f} MB"
        )

        print(
            f"Cache saving time: "
            f"{perf_counter() - start:.3f} seconds"
        )

        return cache_path

    def load_network(self, service_date):

        start = perf_counter()

        cache_path = self.get_cache_path(
            service_date
        )

        if not cache_path.exists():

            raise FileNotFoundError(
                f"Cache not found: {cache_path}"
            )

        print("\nLOADING NETWORK FROM CACHE")
        print("=" * 55)

        print("Cache location:", cache_path)

        network = TransitNetwork()

        network.service_date = date.fromisoformat(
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
                metadata["cache_format_version"]
                != CACHE_FORMAT_VERSION
            ):

                raise ValueError(
                    "Cache format version mismatch."
                )

            if (
                metadata["feed_version"]
                != self.feed_version
            ):

                raise ValueError(
                    "Feed version mismatch."
                )

            if (
                metadata["feed_hash"]
                != self.feed_hash
            ):

                raise ValueError(
                    "Feed hash mismatch."
                )

            if (
                metadata["service_date"]
                != network.service_date.isoformat()
            ):

                raise ValueError(
                    "Service date mismatch."
                )

            for line in file:

                record = json.loads(line)

                record_type = record["type"]

                if record_type == "stop":

                    stop_id = record["stop_id"]

                    if stop_id in network.stops:

                        raise ValueError(
                            "Duplicate stop in cache."
                        )

                    network.stops[stop_id] = {

                        "stop_id": stop_id,

                        "stop_name":
                            record["stop_name"]
                    }

                elif record_type == "trip":

                    trip_id = record["trip_id"]

                    if trip_id in network.trips:

                        raise ValueError(
                            "Duplicate trip in cache."
                        )

                    stop_times = []

                    for item in record["stop_times"]:

                        stop_times.append(

                            StopTime(

                                stop_id=item[0],

                                stop_sequence=item[1],

                                arrival_seconds=item[2],

                                departure_seconds=item[3],

                                pickup_type=item[4],

                                drop_off_type=item[5]
                            )
                        )

                    network.trips[trip_id] = Trip(

                        trip_id=trip_id,

                        route_id=record["route_id"],

                        bus_number=record["bus_number"],

                        stop_times=stop_times
                    )

                    network.total_stop_times += len(
                        stop_times
                    )

                    if len(network.trips) % 10000 == 0:

                        print(
                            f"Loaded trips: "
                            f"{len(network.trips):,}",
                            flush=True
                        )

                else:

                    raise ValueError(
                        f"Unknown record type: {record_type}"
                    )

        # Validate restored network counts.

        if len(network.stops) != metadata["total_stops"]:

            raise ValueError(
                "Stop count mismatch."
            )

        if len(network.trips) != metadata["total_trips"]:

            raise ValueError(
                "Trip count mismatch."
            )

        if (
            network.total_stop_times
            != metadata["total_stop_times"]
        ):

            raise ValueError(
                "Stop-time count mismatch."
            )

        print("\nRebuilding route patterns...")

        network.build_route_patterns()

        print("Rebuilding stop-to-pattern index...")

        network.build_stop_to_pattern_index()

        if (
            len(network.patterns)
            != metadata["total_patterns"]
        ):

            raise ValueError(
                "Route pattern count mismatch."
            )

        if (
            len(network.stop_to_patterns)
            != metadata["indexed_stops"]
        ):

            raise ValueError(
                "Indexed stop count mismatch."
            )

        gc.collect()

        print("\nCACHE NETWORK SUMMARY")
        print("=" * 55)

        print("Service date:", service_date)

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

        print(
            f"Indexed stops: "
            f"{len(network.stop_to_patterns):,}"
        )

        print(
            f"Cache loading time: "
            f"{perf_counter() - start:.3f} seconds"
        )

        return network

    def get_network(
        self,
        service_date,
        force_rebuild=False
    ):

        cache_path = self.get_cache_path(
            service_date
        )

        if cache_path.exists() and not force_rebuild:

            try:

                print("\nCACHE HIT")

                return self.load_network(
                    service_date
                )

            except (
                OSError,
                EOFError,
                ValueError,
                KeyError,
                TypeError,
                IndexError
            ) as error:

                print(
                    f"Cache validation failed: {error}"
                )

                print(
                    "Rebuilding network from PostgreSQL."
                )

        else:

            print("\nCACHE MISS OR REBUILD REQUESTED")

        network = TransitNetwork()

        network.load(service_date)

        self.save_network(network)

        return network


if __name__ == "__main__":

    try:

        print("\nBUSBRIDGE - PERSISTENT NETWORK CACHE")
        print("=" * 55)

        start = perf_counter()

        cache = NetworkCache()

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

        print(
            f"\nTotal initialization time: "
            f"{perf_counter() - start:.3f} seconds"
        )

        print("\nNetwork is ready.")

    except (KeyboardInterrupt, EOFError):

        print("\nCache operation cancelled.")

    except Exception as error:

        print(f"\nCache operation failed: {error}")

        raise
