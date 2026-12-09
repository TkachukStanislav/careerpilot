import json
from datetime import datetime, timezone
from pathlib import Path

RESULTS = Path(__file__).parent / "results.jsonl"


def save_result(suite: str, passed: int, total: int) -> None:
    line = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "suite": suite,
        "passed": passed,
        "total": total,
    }
    with RESULTS.open("a", encoding="utf-8") as file:
        file.write(json.dumps(line, ensure_ascii=False) + "\n")