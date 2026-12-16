
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

DB = Path(os.getenv("DATABASE_DIR", "database"))
FILES = {
    "main.cvd": 365,
    "daily.cvd": 3,
    "bytecode.cvd": 30
}

report = {
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "status": "healthy",
    "files": {},
    "errors": []
}

for name, max_age in FILES.items():
    path = DB / name

    if not path.exists():
        report["errors"].append(f"Missing: {name}")
        continue

    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)

    info = subprocess.run(
        ["sigtool", "--info", str(path)],
        capture_output=True, text=True
    )

    report["files"][name] = {
        "size": path.stat().st_size,
        "sha256": digest.hexdigest(),
        "sigtool_exit_code": info.returncode
    }

    if info.returncode != 0:
        report["errors"].append(f"sigtool failed: {name}")

    if datetime.now().timestamp() - path.stat().st_mtime > max_age * 86400:
        report["errors"].append(f"Outdated: {name}")

with tempfile.NamedTemporaryFile() as temp:
    result = subprocess.run(
        ["clamscan", "--database", str(DB), temp.name],
        capture_output=True, text=True
    )
    if result.returncode not in (0, 1):
        report["errors"].append("ClamAV engine/database load failed")

if report["errors"]:
    report["status"] = "unhealthy"

Path("database-health.json").write_text(
    json.dumps(report, indent=2)
)

print(json.dumps(report, indent=2))
raise SystemExit(1 if report["errors"] else 0)
