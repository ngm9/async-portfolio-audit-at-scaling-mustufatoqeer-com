import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_ENV_FILE)

_database_url: Optional[str] = os.getenv("DATABASE_URL")
if not _database_url:
    raise RuntimeError(
        f"DATABASE_URL is not set. Add it to {_ENV_FILE} (see .env.example)."
    )

DATABASE_URL: str = _database_url

DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "50"))
DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "100"))
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
DEFAULT_AUDIT_PAGE_SIZE: int = int(os.getenv("DEFAULT_AUDIT_PAGE_SIZE", "500"))
MAX_AUDIT_PAGE_SIZE: int = int(os.getenv("MAX_AUDIT_PAGE_SIZE", "5000"))
