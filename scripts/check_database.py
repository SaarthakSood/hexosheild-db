
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DATABASE_DIR = Path("database")

REQUIRED_FILES = [
    "main.cvd",
    "daily.cvd",
    "bytecode.cvd"
]

def check_database():
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "status": "HEALTHY",
        "files": {},
        "errors": []
    }

    for filename in REQUIRED_FILES:
        path = DATABASE_DIR / filename

        if not path.is_file():
            report["errors"].append(f"Missing: {filename}")
            report["files"][filename] = {
                "present": False,
                "valid": False
            }
            continue

        size = path.stat().st_size

        if size < 1024:
            report["errors"].append(f"File too small: {filename}")
            continue

        digest = hashlib.sha256(path.read_bytes()).hexdigest()

        result = subprocess.run(
            ["sigtool", "--info", str(path)],
            capture_output=True,
            text=True
        )

        report["files"][filename] = {
            "present": True,
            "size_bytes": size,
            "sha256": digest,
            "valid": result.returncode == 0,
            "metadata": result.stdout.strip()
        }

        if result.returncode != 0:
            report["errors"].append(
                f"Invalid CVD: {filename}"
            )

    if report["errors"]:
        report["status"] = "INCOMPLETE" if any(
            not item.get("present", False)
            for item in report["files"].values()
        ) else "INVALID"

    Path("database-health.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(report, indent=2))

    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(check_database())
