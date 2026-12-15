# import os
# from pathlib import Path
# from dotenv import load_dotenv

# # Load .env from backend directory and root directory
# env_path = Path(__file__).resolve().parent.parent / ".env"
# root_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
# load_dotenv(dotenv_path=env_path)
# load_dotenv(dotenv_path=root_env_path, override=False)

# class Settings:
#     SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
#     # If the user included /rest/v1 in the URL, strip it to avoid double pathing
#     if SUPABASE_URL.endswith("/rest/v1"):
#         SUPABASE_URL = SUPABASE_URL[:-8].rstrip("/")
#     SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "").strip()
#     DATABASE_URL: str = os.getenv("DATABASE_URL", "")
#     HF_TOKEN: str = os.getenv("HF_TOKEN", "")
#     EMBEDDING_MODEL_NAME: str = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
#     HF_GENERATION_MODEL: str = os.getenv("HF_GENERATION_MODEL", "Qwen/Qwen2.5-72B-Instruct")
   
#     GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
#     GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
#     PORT: int = int(os.getenv("PORT", "8000"))
#     HOST: str = os.getenv("HOST", "0.0.0.0")

# settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    DATABASE_URL: str

    SQL_ECHO: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()