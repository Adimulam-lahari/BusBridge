
from pathlib import Path
from time import perf_counter
from psycopg2 import sql
from src.db_connection import engine

BASE_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = BASE_DIR / "data" / "processed"

TABLES = [
    "stops",
    "routes",
    "calendar",
    "trips",
    "stop_times"
]

EXPECTED_COUNTS = {
    "stops": 10165,
    "routes": 5359,
    "calendar": 62,
    "trips": 76675,
    "stop_times": 2273542
}


def load_table(cursor, table_name):

    file_path = PROCESSED_DIR / f"{table_name}.csv"

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    start_time = perf_counter()

    print(f"\nLoading {table_name}...")

    with open(file_path, "r", encoding="utf-8") as file:

        # Read column names from the CSV header
        import csv

        columns = next(csv.reader(file))

        # Return to the beginning of the file
        file.seek(0)

        copy_query = sql.SQL("""
            COPY {} ({})
            FROM STDIN
            WITH (FORMAT CSV, HEADER TRUE)
        """).format(
            sql.Identifier("public", table_name),
            sql.SQL(", ").join(
                map(sql.Identifier, columns)
            )
        )

        cursor.copy_expert(
            copy_query.as_string(cursor),
            file
        )

    cursor.execute(
        sql.SQL("SELECT COUNT(*) FROM {}").format(
            sql.Identifier("public", table_name)
        )
    )

    count = cursor.fetchone()[0]

    if count != EXPECTED_COUNTS[table_name]:
        raise ValueError(
            f"Unexpected row count for {table_name}: {count}"
        )

    elapsed = perf_counter() - start_time

    print(f"Records loaded: {count:,}")
    print(f"Time taken: {elapsed:.2f} seconds")

    return count


def load_all_data():

    start_time = perf_counter()
    connection = engine.raw_connection()

    try:

        with connection.cursor() as cursor:

            # Prevent accidental duplicate loading
            for table in TABLES:

                cursor.execute(
                    sql.SQL(
                        "SELECT EXISTS (SELECT 1 FROM {})"
                    ).format(
                        sql.Identifier("public", table)
                    )
                )

                if cursor.fetchone()[0]:
                    raise ValueError(
                        f"Table {table} already contains data."
                    )

            total_records = 0

            for table in TABLES:
                total_records += load_table(cursor, table)

        connection.commit()

        elapsed = perf_counter() - start_time

        print("\nDATA LOADING COMPLETED!")
        print(f"Total records: {total_records:,}")
        print(f"Total time: {elapsed:.2f} seconds")

    except Exception as error:

        connection.rollback()

        print("\nData loading failed!")
        print("Transaction rolled back.")
        print(error)

        raise

    finally:
        connection.close()


if __name__ == "__main__":
    load_all_data()
