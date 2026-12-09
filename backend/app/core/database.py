# from typing import Optional
# from supabase import create_client, Client
# from app.core.config import settings
# import logging

# logger = logging.getLogger(__name__)

# supabase_client: Optional[Client] = None

# def get_supabase() -> Optional[Client]:
#     global supabase_client
#     if supabase_client is not None:
#         return supabase_client
    
#     if settings.SUPABASE_URL and settings.SUPABASE_KEY:
#         try:
#             supabase_client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
#             logger.info("Supabase client initialized successfully.")
#             return supabase_client
#         except Exception as e:
#             logger.error(f"Failed to initialize Supabase client: {e}")
#             return None
#     else:
#         logger.warning("SUPABASE_URL and SUPABASE_KEY not configured in .env.")
#         return None

# def is_supabase_configured() -> bool:
#     return bool(settings.SUPABASE_URL and settings.SUPABASE_KEY)


import logging
from typing import Optional

from supabase import create_client, Client
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session,DeclarativeBase

class Base(DeclarativeBase):
    pass

from app.core.config import settings

logger = logging.getLogger(__name__)

# -------------------------------
# Supabase connection (temporary)
# -------------------------------

supabase_client: Optional[Client] = None


def get_supabase() -> Optional[Client]:
    global supabase_client

    if supabase_client is not None:
        return supabase_client

    if settings.SUPABASE_URL and settings.SUPABASE_KEY:
        try:
            supabase_client = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_KEY
            )
            logger.info("Supabase client initialized successfully.")
            return supabase_client
        except Exception as e:
            logger.error("Failed to initialize Supabase: %s", e)
            return None

    logger.warning("Supabase credentials are not configured.")
    return None


def is_supabase_configured() -> bool:
    return bool(settings.SUPABASE_URL and settings.SUPABASE_KEY)


# -------------------------------
# PostgreSQL connection
# -------------------------------

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
