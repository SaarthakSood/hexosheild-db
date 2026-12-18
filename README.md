# HexoShield ClamAV Database

This repository maintains the official ClamAV signature databases consumed by the HexoShield desktop updater.

## Published assets

GitHub Release tag `db` contains:

- `main.cvd`
- `daily.cvd`
- `bytecode.cvd`
- `database-manifest.json` with each CVD's byte size and SHA-256 digest

The desktop updater downloads these assets over HTTPS and verifies the manifest, sizes, and SHA-256 hashes before installing them.

## Automatic refresh

The **Refresh and Validate ClamAV Database** workflow runs every four hours and can also be started manually from GitHub Actions.

1. Uses Cisco Talos' official `cvdupdate` tool to check the advertised database versions and update local CVDs.
2. Uses `sigtool --info` to verify each CVD and record its embedded build time.
3. Loads the database with `clamscan`.
4. Generates a fresh SHA-256 manifest.
5. Replaces the GitHub Release assets only after all validation steps pass.

If any step fails, the release assets are not replaced. The workflow uploads a `database-health-report` artifact containing the health report and manifest.

**Freshness note:** CVD build time is recorded for visibility, but it is not used alone to decide whether a database is stale. `main.cvd` and `bytecode.cvd` can legitimately remain unchanged for long periods. Freshness is checked by `cvdupdate` against ClamAV's advertised database versions.

## Repository checks

The **Database Repository CI** workflow tests the CVD build-time parser and compiles the Python scripts on pushes and pull requests.

Do not manually replace release assets or download CVDs with scripted direct HTTP requests. Use the scheduled/manual `cvdupdate` workflow so version checks and ClamAV's update distribution behavior are respected.
