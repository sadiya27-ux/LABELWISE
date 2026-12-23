import os
import sys

from dotenv import load_dotenv
from sqlalchemy import (
    create_engine, MetaData, Table, select, insert, func, text, inspect
)

load_dotenv(".env")

SOURCE_DB = "sqlite:///instance/food_analyzer.db"
USER_ID = 17
USER_EMAIL = "sadiyaf316@gmail.com"

SHARED_TABLES = [
    "risk_classifications",
    "ingredient_categories",
    "allergens",
    "references",
    "ingredients",
    "ingredient_aliases",
    "ingredient_allergens",
    "ingredient_references",
]

MIGRATION_ORDER = [
    "risk_classifications",
    "ingredient_categories",
    "allergens",
    "references",
    "users",
    "ingredients",
    "ingredient_aliases",
    "ingredient_allergens",
    "ingredient_references",
    "analysis_history",
    "dietary_profiles",
    "feedback",
    "food_products",
    "analysis_details",
    "product_nutrition",
]

def main():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is missing from .env")

    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://", "postgresql+psycopg://", 1
        )
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )

    source_engine = create_engine(SOURCE_DB)
    target_engine = create_engine(database_url, pool_pre_ping=True)

    try:
        source_meta = MetaData()
        target_meta = MetaData()

        source_meta.reflect(bind=source_engine)
        target_meta.reflect(bind=target_engine)

        source_tables = source_meta.tables
        target_tables = target_meta.tables

        if set(source_tables) != set(target_tables):
            raise RuntimeError("Source and Neon table lists do not match.")

        if len(source_tables) != 15:
            raise RuntimeError("Expected exactly 15 source tables.")

        with source_engine.connect() as source:
            user = source.execute(
                select(source_tables["users"]).where(
                    func.lower(source_tables["users"].c.email)
                    == USER_EMAIL.lower()
                )
            ).mappings().all()

            if len(user) != 1 or user[0]["user_id"] != USER_ID:
                raise RuntimeError("Selected account verification failed.")

            analysis_ids = select(
                source_tables["analysis_history"].c.analysis_id
            ).where(
                source_tables["analysis_history"].c.user_id == USER_ID
            )

            product_ids = select(
                source_tables["food_products"].c.product_id
            ).where(
                source_tables["food_products"].c.user_id == USER_ID
            )

            statements = {
                "users": select(source_tables["users"]).where(
                    source_tables["users"].c.user_id == USER_ID
                ),
                "analysis_history": select(
                    source_tables["analysis_history"]
                ).where(
                    source_tables["analysis_history"].c.user_id == USER_ID
                ),
                "dietary_profiles": select(
                    source_tables["dietary_profiles"]
                ).where(
                    source_tables["dietary_profiles"].c.user_id == USER_ID
                ),
                "feedback": select(source_tables["feedback"]).where(
                    source_tables["feedback"].c.user_id == USER_ID
                ),
                "food_products": select(
                    source_tables["food_products"]
                ).where(
                    source_tables["food_products"].c.user_id == USER_ID
                ),
                "analysis_details": select(
                    source_tables["analysis_details"]
                ).where(
                    source_tables["analysis_details"].c.analysis_id.in_(
                        analysis_ids
                    )
                ),
                "product_nutrition": select(
                    source_tables["product_nutrition"]
                ).where(
                    source_tables["product_nutrition"].c.product_id.in_(
                        product_ids
                    )
                ),
            }

            migration_rows = {}

            for table_name in MIGRATION_ORDER:
                if table_name in SHARED_TABLES:
                    statement = select(source_tables[table_name])
                else:
                    statement = statements[table_name]

                migration_rows[table_name] = [
                    dict(row)
                    for row in source.execute(statement).mappings()
                ]

        with target_engine.connect() as target:
            nonempty = []

            for table_name in MIGRATION_ORDER:
                count = target.execute(
                    select(func.count()).select_from(
                        target_tables[table_name]
                    )
                ).scalar_one()

                if count:
                    nonempty.append((table_name, count))

            if nonempty:
                raise RuntimeError(
                    f"Neon is not empty. Import stopped: {nonempty}"
                )

        print("\nMIGRATION PREVIEW")
        total = 0

        for table_name in MIGRATION_ORDER:
            count = len(migration_rows[table_name])
            total += count
            print(f"{table_name}: {count}")

        print("TOTAL RECORDS:", total)
        print("Selected account:", USER_EMAIL)
        print("Other users: excluded")
        print("Neon existing records: 0")

        if "--execute" not in sys.argv:
            print("\nPREVIEW ONLY. No data was imported.")
            print("Run with --execute only when ready.")
            return

        print("\nStarting migration...")

        with target_engine.begin() as target:
            for table_name in MIGRATION_ORDER:
                rows = migration_rows[table_name]

                if rows:
                    target.execute(
                        insert(target_tables[table_name]), rows
                    )

            target_inspector = inspect(target_engine)

            for table_name in MIGRATION_ORDER:
                pk_columns = target_inspector.get_pk_constraint(
                    table_name
                )["constrained_columns"]

                if len(pk_columns) != 1:
                    raise RuntimeError(
                        f"Unexpected primary key on {table_name}"
                    )

                pk = pk_columns[0]

                sequence_sql = text(
                    f'''SELECT setval(
                        pg_get_serial_sequence(
                            :qualified_table, :pk
                        ),
                        COALESCE(MAX("{pk}"), 1),
                        MAX("{pk}") IS NOT NULL
                    ) FROM "{table_name}"'''
                )

                target.execute(
                    sequence_sql,
                    {
                        "qualified_table": f'"public"."{table_name}"',
                        "pk": pk,
                    },
                )

            for table_name in MIGRATION_ORDER:
                actual = target.execute(
                    select(func.count()).select_from(
                        target_tables[table_name]
                    )
                ).scalar_one()

                expected = len(migration_rows[table_name])

                if actual != expected:
                    raise RuntimeError(
                        f"Count mismatch in {table_name}: "
                        f"expected {expected}, got {actual}"
                    )

        print("\nMIGRATION SUCCESSFUL")
        print("All table counts verified.")
        print("Existing IDs and sequences preserved.")
        print("Original SQLite database was not modified.")

    finally:
        source_engine.dispose()
        target_engine.dispose()


if __name__ == "__main__":
    main()
