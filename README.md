# Backup Manager

A backup tool with checksum verification, retention policy, and a web UI for selective restore (full archive or individual files).

## What it does

- Creates compressed backups (`.tar.gz`) of a configured source directory
- Verifies backup integrity via SHA256 checksum
- Enforces a retention policy (keeps only the N most recent backups)
- Provides a REST API + web UI to: trigger backups, list archives, browse archive contents, and restore either the full archive or a single file

## Tech stack

- Python 3, `tarfile`, `hashlib` (core backup logic)
- FastAPI + Uvicorn (REST API)
- Vanilla HTML/JS (no framework — single-file UI)

## Architecture

\`\`\`
backup_tool.py   → core logic (create, verify, restore, cleanup)
api.py           → FastAPI layer exposing REST endpoints
static/index.html → web UI consuming the API
config.json      → persisted configuration (source dir, backup dir, retention count)
\`\`\`

## Installation

\`\`\`bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config.example.json config.json
\`\`\`

## Running

\`\`\`bash
uvicorn api:app --reload --port 8001
\`\`\`

Open `http://localhost:8001` for the web UI, or `http://localhost:8001/docs` for the interactive API documentation.

## CLI usage (without the API)

\`\`\`bash
python3 backup_tool.py
\`\`\`

## Production Considerations

This project runs as the current user, with restore overwriting files directly into the original location. For a real production deployment, the following would be required:

### Dedicated service account

Running as a dedicated low-privilege system user (not root, not a regular login user) rather than the current user account, following the principle of least privilege:

\`\`\`bash
sudo useradd -r -s /usr/sbin/nologin backupsvc
sudo chown -R backupsvc:backupsvc backups/ test-data/
sudo -u backupsvc python3 backup_tool.py
\`\`\`

### Ownership and permission preservation on restore

`tarfile` preserves file permissions by default on archive creation, but restoring original owner/group requires root privileges and `numeric_owner=True`:

\`\`\`python
tar.extractall(path=restore_dir, numeric_owner=True)
\`\`\`

Without elevated privileges, restored files are owned by whichever user runs the restore operation, not necessarily the original owner.

### Scaling to many servers (agent-based architecture)

The current implementation is a single-host tool. Scaling to manage backups across many servers (e.g. 1000+) would require moving from a standalone script to an **agent + central controller** architecture:

- **Agent**: a lightweight service running on each managed server, exposing a REST API (similar to `api.py`) that accepts commands (run backup, restore file X, report backup status)
- **Central controller**: a server that maintains an inventory of all agents, dispatches commands, and aggregates status/health across the fleet — conceptually similar to how configuration management tools (Ansible, Salt) or commercial monitoring platforms (CheckMK) operate

This would involve:
- Authentication between controller and agents (mutual TLS or API keys)
- A message queue or polling mechanism for command dispatch
- Centralized logging/status aggregation (could reuse the Prometheus exporter pattern built in the System Health Monitor project)

This is documented here as the intended evolution path, not implemented in this version — the current tool is scoped to single-host backup management with a full-featured local UI.
\`\`\`
