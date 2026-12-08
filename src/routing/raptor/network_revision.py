
from sqlalchemy import text

from src.db_connection import engine


REVISION_QUERY = text("""
    SELECT
        revision,
        updated_at,
        last_modified_table
    FROM public.network_metadata
    WHERE id = 1
""")


def get_network_metadata(connection=None):

    if connection is not None:

        row = connection.execute(
            REVISION_QUERY
        ).mappings().one()

        return dict(row)

    with engine.connect() as db_connection:

        row = db_connection.execute(
            REVISION_QUERY
        ).mappings().one()

        return dict(row)


def get_network_revision(connection=None):

    metadata = get_network_metadata(
        connection
    )

    return int(metadata["revision"])


def display_network_metadata():

    metadata = get_network_metadata()

    print("\nBUSBRIDGE - NETWORK REVISION")
    print("=" * 55)

    print(
        "Current revision:",
        metadata["revision"]
    )

    print(
        "Last updated:",
        metadata["updated_at"]
    )

    print(
        "Last modified table:",
        metadata["last_modified_table"]
    )

    print("\nDatabase revision retrieved successfully.")


if __name__ == "__main__":

    display_network_metadata()
