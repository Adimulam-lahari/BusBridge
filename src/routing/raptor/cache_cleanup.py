
import argparse
import re

from datetime import date

from src.routing.raptor.network_cache import (
    CACHE_DIRECTORY
)

from src.routing.raptor.network_revision import (
    get_network_revision
)

from src.routing.raptor.revision_aware_cache import (
    RevisionAwareCache
)


class CacheCleanup:

    def __init__(self):

        self.cache = RevisionAwareCache()

    def cleanup(
        self,
        service_date,
        dry_run=True
    ):

        service_date = date.fromisoformat(
            service_date
        ).isoformat()

        current_revision = get_network_revision()

        self.cache.database_revision = (
            current_revision
        )

        current_cache = self.cache.get_cache_path(
            service_date
        )

        print("\nBUSBRIDGE - CACHE CLEANUP")
        print("=" * 55)

        print("Service date:", service_date)

        print(
            "Current database revision:",
            current_revision
        )

        print(
            "Mode:",
            "DRY RUN" if dry_run else "DELETE"
        )

        print(
            "Cache directory:",
            CACHE_DIRECTORY
        )

        if not current_cache.is_file():

            print(
                "\nCleanup cancelled."
            )

            print(
                "Current revision cache does not exist."
            )

            return

        self.cache.validate_revision_metadata(
            service_date
        )

        prefix = (
            f"network_{service_date}_"
            f"{self.cache.feed_version}_"
            f"{self.cache.feed_hash[:12]}_"
        )

        revision_pattern = re.compile(
            re.escape(prefix)
            + r"rev(\d+)_v2\.jsonl\.gz"
        )

        legacy_filename = (
            prefix + "v1.jsonl.gz"
        )

        retained_files = []

        outdated_files = []

        ignored_files = []

        total_recoverable_bytes = 0

        for file in sorted(
            CACHE_DIRECTORY.iterdir()
        ):

            if (
                not file.is_file()
                or file.is_symlink()
            ):

                continue

            if file == current_cache:

                retained_files.append(file)

                continue

            if file.name == legacy_filename:

                outdated_files.append(file)

                total_recoverable_bytes += (
                    file.stat().st_size
                )

                continue

            match = revision_pattern.fullmatch(
                file.name
            )

            if match:

                file_revision = int(
                    match.group(1)
                )

                if file_revision < current_revision:

                    outdated_files.append(file)

                    total_recoverable_bytes += (
                        file.stat().st_size
                    )

                else:

                    ignored_files.append(file)

            else:

                ignored_files.append(file)

        print("\nFILES TO RETAIN")
        print("-" * 55)

        for file in retained_files:

            print(file.name)

        print("\nOUTDATED CACHE FILES")
        print("-" * 55)

        for file in outdated_files:

            size_mb = (
                file.stat().st_size
                / (1024 * 1024)
            )

            print(file.name)

            print(
                f"Size: {size_mb:.2f} MB"
            )

        print("\nIGNORED FILES")
        print("-" * 55)

        for file in ignored_files:

            print(file.name)

        recoverable_mb = (
            total_recoverable_bytes
            / (1024 * 1024)
        )

        print("\nCLEANUP SUMMARY")
        print("=" * 55)

        print(
            "Retained files:",
            len(retained_files)
        )

        print(
            "Outdated files:",
            len(outdated_files)
        )

        print(
            "Ignored files:",
            len(ignored_files)
        )

        print(
            f"Recoverable storage: "
            f"{recoverable_mb:.2f} MB"
        )

        if dry_run:

            print(
                "\nDRY RUN COMPLETE."
            )

            print(
                "No files were deleted."
            )

            return

        if get_network_revision() != current_revision:

            print(
                "\nCleanup cancelled."
            )

            print(
                "Database revision changed."
            )

            return

        deleted_files = 0

        recovered_bytes = 0

        for file in outdated_files:

            if (
                get_network_revision()
                != current_revision
            ):

                print(
                    "\nDatabase revision changed."
                )

                print(
                    "Stopping cleanup."
                )

                break

            try:

                if (
                    not current_cache.is_file()
                    or file.is_symlink()
                ):

                    print(
                        "Skipping:",
                        file.name
                    )

                    continue

                size = file.stat().st_size

                file.unlink()

                deleted_files += 1

                recovered_bytes += size

                print(
                    "Deleted:",
                    file.name
                )

            except OSError as error:

                print(
                    f"Unable to delete "
                    f"{file.name}: {error}"
                )

        print("\nFINAL CLEANUP RESULTS")
        print("=" * 55)

        print(
            "Deleted files:",
            deleted_files
        )

        print(
            f"Recovered storage: "
            f"{recovered_bytes / (1024 * 1024):.2f} MB"
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="BusBridge cache cleanup"
    )

    parser.add_argument(
        "--date",
        required=True,
        help="Service date in YYYY-MM-DD format"
    )

    parser.add_argument(
        "--delete",
        action="store_true",
        help="Actually delete outdated cache files"
    )

    args = parser.parse_args()

    cleanup = CacheCleanup()

    cleanup.cleanup(
        service_date=args.date,
        dry_run=not args.delete
    )
