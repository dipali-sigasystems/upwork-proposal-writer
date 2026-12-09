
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
from app.models.profile import Profile


def load_json(filename):
    path = BACKEND_ROOT / filename

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_timestamp(value):
    if not value or isinstance(value, datetime):
        return value

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )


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


def prepare_record(record):
    columns = Profile.__table__.columns
    valid_columns = {column.name: column for column in columns}

    prepared = {}

    for name, value in record.items():
        if name not in valid_columns:
            continue

        column = valid_columns[name]

        if value is None:
            prepared[name] = None
            continue

        if isinstance(column.type, PGUUID):
            prepared[name] = uuid.UUID(str(value))

        elif isinstance(column.type, DateTime):
            prepared[name] = normalize_timestamp(value)

        elif name == "embedding":
            prepared[name] = normalize_embedding(value)

        else:
            prepared[name] = value

    # Check required fields before attempting database insertion.
    for column in columns:
        if (
            not column.nullable
            and column.default is None
            and column.server_default is None
            and column.name not in prepared
        ):
            raise ValueError(
                f"Missing required field '{column.name}' "
                f"for profile {record.get('id')}"
            )

    return prepared


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually insert profiles into PostgreSQL"
    )
    args = parser.parse_args()

    supabase_records = load_json("supabase_export/profiles.json")
    cache_records = load_json("local_profiles_cache.json")

    # Convert both sources into dictionaries keyed by profile ID.
    supabase = {
        str(record["id"]): record
        for record in supabase_records
    }

    cache = {
        str(key): value
        for key, value in cache_records.items()
    }

    # Cache takes precedence because its shared records
    # have equal or newer updated_at timestamps.
    merged = {**supabase, **cache}

    prepared_records = []

    for profile_id, record in merged.items():
        record = dict(record)
        record["id"] = profile_id

        prepared_records.append(prepare_record(record))

    print("Profile import validation")
    print("-------------------------")
    print("Supabase profiles:", len(supabase))
    print("Cache profiles:", len(cache))
    print("Unique profiles:", len(prepared_records))

    for record in prepared_records:
        embedding = record.get("embedding")
        print(
            f"{record.get('name')}: "
            f"ID={record['id']}, "
            f"embedding_dimensions="
            f"{len(embedding) if embedding is not None else 0}"
        )

    if not args.apply:
        print("\nDRY RUN: No database records were inserted.")
        print("If validation looks correct, run with --apply.")
        return

    session = SessionLocal()

    try:
        existing_count = session.query(Profile).count()

        if existing_count != 0:
            raise RuntimeError(
                f"Profiles table is not empty ({existing_count} records). "
                "Stopping to avoid duplicate imports."
            )

        for record in prepared_records:
            session.add(Profile(**record))

        session.commit()

        imported_count = session.query(Profile).count()

        print("\nImport completed successfully.")
        print("Profiles now in PostgreSQL:", imported_count)

        if imported_count != len(prepared_records):
            raise RuntimeError("Imported profile count does not match.")

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


if __name__ == "__main__":
    main()
