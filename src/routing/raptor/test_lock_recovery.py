
from time import perf_counter

from filelock import FileLock, Timeout

from src.routing.raptor import locked_network_cache

from src.routing.raptor.locked_network_cache import (
    LockedNetworkCache
)


SERVICE_DATE = "2026-12-07"

TEST_TIMEOUT_SECONDS = 3


def test_lock_timeout():

    print("\nTEST 1 - LOCK TIMEOUT")
    print("=" * 55)

    cache = LockedNetworkCache()

    lock_path = cache.get_lock_path(
        SERVICE_DATE
    )

    external_lock = FileLock(
        str(lock_path)
    )

    original_timeout = (
        locked_network_cache.LOCK_TIMEOUT_SECONDS
    )

    locked_network_cache.LOCK_TIMEOUT_SECONDS = (
        TEST_TIMEOUT_SECONDS
    )

    try:

        with external_lock.acquire(timeout=5):

            print("External lock acquired.")

            print(
                "Attempting to acquire "
                "the same lock..."
            )

            start = perf_counter()

            try:

                with cache.acquire_cache_lock(
                    SERVICE_DATE
                ):

                    raise AssertionError(
                        "Lock should not have "
                        "been acquired."
                    )

            except RuntimeError as error:

                if not isinstance(
                    error.__cause__,
                    Timeout
                ):

                    raise

                elapsed = perf_counter() - start

                print(
                    "Expected timeout detected."
                )

                print(
                    f"Waiting time: "
                    f"{elapsed:.3f} seconds"
                )

                print("Error:", error)

                print("TEST 1: PASS")

    finally:

        locked_network_cache.LOCK_TIMEOUT_SECONDS = (
            original_timeout
        )


def test_exception_recovery():

    print("\nTEST 2 - EXCEPTION RECOVERY")
    print("=" * 55)

    cache = LockedNetworkCache()

    try:

        with cache.acquire_cache_lock(
            SERVICE_DATE
        ):

            print(
                "\nSimulating an unexpected error..."
            )

            raise ValueError(
                "Simulated cache operation failure."
            )

    except ValueError as error:

        if str(error) != (
            "Simulated cache operation failure."
        ):

            raise

        print(
            "Expected exception detected:",
            error
        )

    print(
        "\nAttempting to reacquire the lock..."
    )

    original_timeout = (
        locked_network_cache.LOCK_TIMEOUT_SECONDS
    )

    locked_network_cache.LOCK_TIMEOUT_SECONDS = (
        TEST_TIMEOUT_SECONDS
    )

    try:

        with cache.acquire_cache_lock(
            SERVICE_DATE
        ):

            print(
                "Lock successfully reacquired."
            )

            print("TEST 2: PASS")

    finally:

        locked_network_cache.LOCK_TIMEOUT_SECONDS = (
            original_timeout
        )


def run_tests():

    print("\nBUSBRIDGE - LOCK RECOVERY TESTS")
    print("=" * 55)

    test_lock_timeout()

    test_exception_recovery()

    print("\nFINAL TEST SUMMARY")
    print("=" * 55)

    print("Lock timeout: PASS")

    print("Exception recovery: PASS")

    print("Total tests: 2")

    print("Passed: 2")

    print("Failed: 0")

    print("\nAll lock recovery tests passed.")


if __name__ == "__main__":

    run_tests()
