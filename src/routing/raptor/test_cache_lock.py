
from time import sleep, perf_counter
from datetime import datetime

from src.routing.raptor.locked_network_cache import (
    LockedNetworkCache
)


SERVICE_DATE = "2026-12-07"

HOLD_SECONDS = 30


def test_lock():

    cache = LockedNetworkCache()

    print("\nBUSBRIDGE - CACHE LOCK TEST")
    print("=" * 55)

    print("Service date:", SERVICE_DATE)

    print(
        "Lock holding duration:",
        HOLD_SECONDS,
        "seconds"
    )

    with cache.acquire_cache_lock(SERVICE_DATE):

        start = perf_counter()

        print(
            "\nLock acquired at:",
            datetime.now().strftime("%H:%M:%S")
        )

        print(
            "\nStart the second terminal now."
        )

        for remaining in range(
            HOLD_SECONDS,
            0,
            -1
        ):

            print(
                f"Holding lock: "
                f"{remaining} seconds remaining",
                flush=True
            )

            sleep(1)

        print(
            f"\nLock held for: "
            f"{perf_counter() - start:.3f} seconds"
        )

    print(
        "\nLock released at:",
        datetime.now().strftime("%H:%M:%S")
    )

    print("\nLock holding test completed.")


if __name__ == "__main__":

    test_lock()
