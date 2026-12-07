"""Where the data lives, read from SEMG_DATA_DIR in .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def get_data_dir() -> Path:
    """Data root (holds grabmyo/, reports/, ...), read from SEMG_DATA_DIR. Raise if unset or not a folder."""
    data_dir = os.environ.get("SEMG_DATA_DIR")
    if not data_dir:
        raise RuntimeError(
            "SEMG_DATA_DIR is not set. Please set it in your .env file or environment."
        )
    data_path = Path(data_dir)
    if not data_path.is_dir():
        raise RuntimeError(f"SEMG_DATA_DIR is not a folder: {data_path}")
    return data_path


def raw_dir() -> Path:
    """Raw GRABMyo download (read-only). Raise if missing."""
    raw_path = get_data_dir() / "grabmyo"
    if raw_path.is_dir():
        return raw_path
    raise RuntimeError(f"grabmyo folder not found: {raw_path}")


def reports_dir() -> Path:
    """Output folder for reports; created if missing."""
    reports_path = get_data_dir() / "reports"
    reports_path.mkdir(parents=True, exist_ok=True)
    return reports_path
