"""Real SEC data for the tests: recorded on disk, or downloaded now."""
import json
from pathlib import Path

RECORDED = Path(__file__).resolve().parent.parent / "recorded"
COMPANIES = ["AAPL", "MSFT", "KO", "WMT", "HD", "JNJ", "KR", "CRM"]


def recorded(name: str) -> dict:
    return json.loads((RECORDED / f"{name}.json").read_text())
