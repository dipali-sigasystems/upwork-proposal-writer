from sqlalchemy import inspect
from app.core.database import engine


with engine.connect() as connection:
    inspector = inspect(connection)

    columns = inspector.get_columns("projects")

    print("\nPROJECT TABLE COLUMNS:\n")

    for column in columns:
        print(
            f"Name: {column['name']}, "
            f"Nullable: {column['nullable']}, "
            f"Default: {column['default']}"
        )