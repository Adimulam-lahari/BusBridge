
from pathlib import Path
from sqlalchemy import text
from src.db_connection import engine

BASE_DIR = Path(__file__).resolve().parents[2]

SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def create_tables():

    print("Creating BusBridge database tables...")

    sql_script = SCHEMA_PATH.read_text(
        encoding="utf-8"
    )

    with engine.begin() as connection:

        connection.execute(text(sql_script))

    print("All database tables created successfully!")


if __name__ == "__main__":
    create_tables()
