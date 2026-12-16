
import json
import sys
import uuid
import argparse

from pathlib import Path
from datetime import datetime

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy import DateTime

from app.core.database import SessionLocal
from app.models.portfolio_project1 import PortfolioProject


def load_json(filename):
    with open(BACKEND_ROOT / filename, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_timestamp(value):
    if not value or isinstance(value, datetime):
        return value

    value = value.replace("Z", "+00:00")

    formats = [
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    raise ValueError(f"Unsupported timestamp format: {value}")


def normalize_embedding(value):
    if value is None:
        return None

    if isinstance(value, str):
        value = json.loads(value)

    result = [float(x) for x in value]

    if len(result) != 384:
        raise ValueError(
            f"Expected 384 embedding values, got {len(result)}"
        )

    return result


def prepare_record(record, original_id):
    columns = {
        column.name: column
        for column in PortfolioProject.__table__.columns
    }

    prepared = {}

    for name, value in record.items():
        if name not in columns or name == "id":
            continue

        if name == "legacy_id":
            continue

        column = columns[name]

        # Skip empty timestamps so SQLAlchemy can use model defaults.
        if isinstance(column.type, DateTime):
            if not value:
                continue

            prepared[name] = normalize_timestamp(value)

        elif value is None:
            prepared[name] = None

        elif isinstance(column.type, PGUUID):
            prepared[name] = uuid.UUID(str(value))

        elif name == "embedding":
            prepared[name] = normalize_embedding(value)

        else:
            prepared[name] = value

    # Preserve valid UUIDs. Generate a UUID for non-UUID legacy IDs.
    try:
        prepared["id"] = uuid.UUID(str(original_id))
    except ValueError:
        prepared["id"] = uuid.uuid4()
        prepared["legacy_id"] = str(original_id)

    return prepared


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    supabase_records = load_json(
        "supabase_export/portfolio_projects.json"
    )

    cache_records = load_json("local_portfolio_cache.json")

    # Merge both sources, giving cache records priority.
    merged = {
        str(record["id"]): record
        for record in supabase_records
    }

    for project_id, record in cache_records.items():
        merged[str(project_id)] = record

    prepared_records = [
        prepare_record(record, project_id)
        for project_id, record in merged.items()
    ]

    print("Portfolio import validation")
    print("---------------------------")
    print("Supabase projects:", len(supabase_records))
    print("Cache projects:", len(cache_records))
    print("Unique projects:", len(prepared_records))

    for record in prepared_records:
        embedding = record.get("embedding")

        print(
            f"{record.get('title')}: "
            f"ID={record['id']}, "
            f"profile_id={record.get('profile_id')}, "
            f"embedding_dimensions="
            f"{len(embedding) if embedding is not None else 0}, "
            f"legacy_id={record.get('legacy_id')}"
        )

    if not args.apply:
        print("\nDRY RUN: No records inserted.")
        print("Review the output before using --apply.")
        return

    session = SessionLocal()

    try:
        existing_count = session.query(PortfolioProject).count()

        if existing_count != 0:
            raise RuntimeError(
                f"Portfolio table is not empty ({existing_count}). "
                "Stopping to prevent duplicate imports."
            )

        for record in prepared_records:
            session.add(PortfolioProject(**record))

        session.commit()

        imported_count = session.query(PortfolioProject).count()

        print("\nImport completed successfully.")
        print("Portfolio projects now in PostgreSQL:", imported_count)

        if imported_count != len(prepared_records):
            raise RuntimeError("Imported project count does not match.")

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


if __name__ == "__main__":
    main()
