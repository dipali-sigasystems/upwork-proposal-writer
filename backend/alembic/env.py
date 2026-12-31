
import sys
from pathlib import Path
from logging.config import fileConfig

from sqlalchemy import create_engine
from sqlalchemy.engine import Connection
from sqlalchemy.pool import NullPool
from pgvector.sqlalchemy import Vector

# Add backend folder to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alembic import context
from app.core.config import settings
from app.models.base import Base
import app.models


# Alembic configuration
config = context.config

# Configure logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Load database URL
database_url = settings.DATABASE_URL

if not database_url:
    raise ValueError("DATABASE_URL is missing from .env")

config.set_main_option(
    "sqlalchemy.url",
    database_url.replace("%", "%%")
)


# Register SQLAlchemy models
target_metadata = Base.metadata


# Handle pgvector during autogeneration
def render_item(type_, obj, autogen_context):
    if type_ == "type" and isinstance(obj, Vector):
        autogen_context.imports.add(
            "from pgvector.sqlalchemy import Vector"
        )
        return f"Vector({obj.dim})"

    return False


# Offline migrations
def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        render_item=render_item,
    )

    with context.begin_transaction():
        context.run_migrations()


# Execute migrations using an existing connection
def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        render_item=render_item,
    )

    with context.begin_transaction():
        context.run_migrations()


# Online migrations using synchronous SQLAlchemy
def run_migrations_online() -> None:
    connectable = create_engine(
        database_url,
        poolclass=NullPool,
    )

    try:
        with connectable.connect() as connection:
            do_run_migrations(connection)
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
