"""Shared MySQL connection settings for the MedAxis scripts.

Settings come from environment variables, or from a `.env` file in the project root
(copy `.env.example` to `.env`). No credentials are stored in the code.
"""
import os
from pathlib import Path
from urllib.parse import quote_plus

from sqlalchemy import create_engine


def _load_dotenv() -> None:
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def get_engine(database: str):
    """SQLAlchemy engine for one of the layer databases (medaxis_bronze / _silver / _gold)."""
    password = os.environ.get("MEDAXIS_DB_PASSWORD")
    if password is None:
        raise SystemExit("MEDAXIS_DB_PASSWORD is not set. Copy .env.example to .env and fill it in.")
    user = os.environ.get("MEDAXIS_DB_USER", "root")
    host = os.environ.get("MEDAXIS_DB_HOST", "localhost")
    port = os.environ.get("MEDAXIS_DB_PORT", "3306")
    return create_engine(f"mysql+pymysql://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{database}")
