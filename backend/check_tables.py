from sqlalchemy import inspect
from app.core.database import engine


def main():
    with engine.connect() as connection:
        tables = inspect(connection).get_table_names()

        print("\nDatabase tables:")
        for table in tables:
            print("-", table)


if __name__ == "__main__":
    main()