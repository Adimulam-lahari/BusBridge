
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

GTFS_DIR = BASE_DIR / "data" / "raw" / "gtfs"


def inspect_file(filename):

    file_path = GTFS_DIR / filename

    df = pd.read_csv(
        file_path,
        dtype=str,
        low_memory=False
    )

    print("\n" + "=" * 60)
    print("FILE:", filename)
    print("=" * 60)

    print("\nTotal rows:", len(df))
    print("Total columns:", len(df.columns))

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nFirst 5 records:")
    print(df.head().to_string(index=False))

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nDuplicate rows:")
    print(df.duplicated().sum())


if __name__ == "__main__":

    files = [
        "stops.txt",
        "routes.txt",
        "trips.txt",
        "stop_times.txt",
        "calendar.txt",
        "feed_info.txt"
    ]

    for filename in files:
        inspect_file(filename)
