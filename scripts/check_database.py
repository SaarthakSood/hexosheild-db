#!/usr/bin/env python3
"""Validate the integrity and age of ClamAV CVD signature databases."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DB = Path(os.getenv("DATABASE_DIR", "database"))
FILES = {
    "main.cvd": 365,
    "daily.cvd": 3,
    "bytecode.cvd": 30,
}


def parse_build_time(sigtool_output: str) -> datetime | None:
    """Parse the Build time field emitted by sigtool --info.

    ClamAV normally includes a numeric UTC offset. Older output without an
    offset is treated as UTC rather than using the runner's local timezone.
    """
    match = re.search(
        r"^\s*Build time:\s*(.+?)\s*$",
        sigtool_output,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if not match:
        return None

    value = match.group(1)
    for fmt in ("%d %b %Y %H:%M %z", "%d %b %Y %H:%M", "%d %b %Y %H-%M %z", "%d %b %Y %H-%M"):
        try:
            parsed = datetime.strptime(value, fmt)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def main() -> int:
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "status": "healthy",
        "files": {},
        "errors": [],
    }

    for name, max_age in FILES.items():
        path = DB / name
        if not path.is_file():
            report["errors"].append(f"Missing: {name}")
            continue

        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)

        info = subprocess.run(
            ["sigtool", "--info", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        report["files"][name] = {
            "size": path.stat().st_size,
            "sha256": digest.hexdigest(),
            "sigtool_exit_code": info.returncode,
        }

        if info.returncode != 0:
            report["errors"].append(f"sigtool failed: {name}")

        built = parse_build_time(info.stdout)
        if built is None:
            report["errors"].append(f"Build time unreadable: {name}")
        else:
            report["files"][name]["build_time"] = built.isoformat()
            age_seconds = (
                datetime.now(timezone.utc) - built.astimezone(timezone.utc)
            ).total_seconds()
            if age_seconds > max_age * 86400:
                report["errors"].append(f"Outdated: {name}")

    with tempfile.NamedTemporaryFile() as temp:
        result = subprocess.run(
            ["clamscan", "--database", str(DB), temp.name],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode not in (0, 1):
            report["errors"].append("ClamAV engine/database load failed")

    if report["errors"]:
        report["status"] = "unhealthy"

    Path("database-health.json").write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
