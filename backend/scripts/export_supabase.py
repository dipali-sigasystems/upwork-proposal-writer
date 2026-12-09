
import json
from pathlib import Path
from datetime import datetime, date
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import get_supabase

EXPORT_DIR = Path(__file__).resolve().parent.parent / "supabase_export"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def json_serializer(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def export_table(client, table_name):
    print(f"Exporting {table_name}...")

    all_records = []
    page_size = 500
    start = 0

    while True:
        response = (
            client.table(table_name)
            .select("*")
            .range(start, start + page_size - 1)
            .execute()
        )

        records = response.data or []
        all_records.extend(records)

        if len(records) < page_size:
            break

        start += page_size

    output_file = EXPORT_DIR / f"{table_name}.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            all_records,
            file,
            indent=2,
            ensure_ascii=False,
            default=json_serializer
        )

    print(f"Exported {len(all_records)} records to {output_file}")


def main():
    client = get_supabase()

    if client is None:
        raise RuntimeError("Supabase connection failed.")

    export_table(client, "profiles")
    export_table(client, "portfolio_projects")

    print("\nSupabase export completed.")


if __name__ == "__main__":
    main()
