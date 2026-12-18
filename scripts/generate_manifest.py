#!/usr/bin/env python3
"""Generate a database integrity manifest for ClamAV database files."""
import json
import hashlib
import sys
from pathlib import Path
from datetime import datetime, timezone


def file_info(path):
    """Compute SHA-256 and size for a file, streaming in 1 MiB chunks."""
    p = Path(path)
    if not p.exists():
        print(f"ERROR: Required file not found: {path}", file=sys.stderr)
        sys.exit(1)
    sha256 = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            sha256.update(chunk)
    return {'size': p.stat().st_size, 'sha256': sha256.hexdigest()}


required_files = ['main.cvd', 'daily.cvd', 'bytecode.cvd']
files = {}
for name in required_files:
    path = f'database/{name}'
    files[name] = file_info(path)

manifest = {
    'schema_version': 1,
    'release_tag': 'db',
    'generated_at': datetime.now(timezone.utc).isoformat(),
    'files': files,
}
Path('database-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
