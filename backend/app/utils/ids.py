"""Unique human-readable identifier generators."""
from datetime import datetime, timezone
import secrets


def generate_patient_code() -> str:
    year = datetime.now(timezone.utc).strftime("%Y")
    token = secrets.token_hex(3).upper()
    return f"PT-{year}-{token}"


def generate_consultation_code() -> str:
    stamp = datetime.now(timezone.utc).strftime("%y%m%d")
    token = secrets.token_hex(2).upper()
    return f"OPD-{stamp}-{token}"
