
import requests
from pathlib import Path
from zipfile import ZipFile

# Dataset URL
GTFS_URL = "https://maps.reclaim.city/gtfs/bengaluru.zip"

# Project directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Raw data directory
RAW_DIR = BASE_DIR / "data" / "raw"

ZIP_PATH = RAW_DIR / "bengaluru.zip"
EXTRACT_DIR = RAW_DIR / "gtfs"


def download_gtfs():

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("Downloading Bengaluru bus data...")

    with requests.get(
        GTFS_URL, stream=True, timeout=120
    ) as response:

        response.raise_for_status()

        with open(ZIP_PATH, "wb") as file:
            for chunk in response.iter_content(
                chunk_size=8192
            ):
                file.write(chunk)

    print("Download completed!")


def extract_gtfs():

    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)

    with ZipFile(ZIP_PATH, "r") as zip_file:

        for member in zip_file.infolist():
            if (
                not member.is_dir()
                and member.filename.endswith(".txt")
                and Path(member.filename).name == member.filename
            ):
                zip_file.extract(member, EXTRACT_DIR)

    print("Extraction completed!")

    print("\nAvailable GTFS files:")

    for file in EXTRACT_DIR.iterdir():
        print(file.name)


if __name__ == "__main__":
    download_gtfs()
    extract_gtfs()
