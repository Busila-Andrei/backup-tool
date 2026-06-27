import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backup_tool import (
    load_config,
    create_backup,
    calculate_checksum,
    save_checksum,
    verify_backup,
    list_archive_contents,
    restore_backup,
    restore_single_file,
    cleanup_old_backups,
)


app = FastAPI()

class ConfigUpdate(BaseModel):
    source_dir: str
    backup_dir: str
    keep_last: int

class RestoreFileRequest(BaseModel):
    file_name: str


@app.get("/")
def serve_index():
    return FileResponse("static/index.html")


@app.get("/config")
def get_config():
    return load_config()


@app.put("/config")
def update_config(new_config: ConfigUpdate):
    with open("config.json", "w") as f:
        json.dump(new_config.dict(), f, indent=2)
    return {"status": "updated", "config": new_config.dict()}


@app.get("/backups")
def get_backups():
    config = load_config()
    backup_dir = config["backup_dir"]

    if not os.path.exists(backup_dir):
        return []

    files = sorted([
        f for f in os.listdir(backup_dir)
        if f.endswith(".tar.gz")
    ], reverse=True)

    result = []
    for f in files:
        full_path = os.path.join(backup_dir, f)
        result.append({
            "name": f,
            "size_bytes": os.path.getsize(full_path),
            "created": os.path.getmtime(full_path),
            "verified": verify_backup(full_path),
        })
    return result


@app.get("/backups/{name}/files")
def get_backup_files(name: str):
    config = load_config()
    backup_path = os.path.join(config["backup_dir"], name)

    if not os.path.exists(backup_path):
        raise HTTPException(status_code=404, detail="Backup not found")

    return list_archive_contents(backup_path)


@app.post("/backups/run")
def run_backup():
    config = load_config()
    backup_path = create_backup(config["source_dir"], config["backup_dir"])
    checksum = calculate_checksum(backup_path)
    save_checksum(backup_path, checksum)
    cleanup_old_backups(config["backup_dir"], config["keep_last"])
    return {"status": "created", "backup": os.path.basename(backup_path)}


@app.post("/backups/{name}/restore")
def restore_full(name: str):
    config = load_config()
    backup_path = os.path.join(config["backup_dir"], name)

    if not os.path.exists(backup_path):
        raise HTTPException(status_code=404, detail="Backup not found")

    restore_target = os.path.dirname(config["source_dir"]) or "."
    restore_backup(backup_path, restore_target)
    return {"status": "restored", "backup": name}


@app.post("/backups/{name}/restore-file")
def restore_file(name: str, request: RestoreFileRequest):
    config = load_config()
    backup_path = os.path.join(config["backup_dir"], name)

    if not os.path.exists(backup_path):
        raise HTTPException(status_code=404, detail="Backup not found")

    restore_target = os.path.dirname(config["source_dir"]) or "."
    restore_single_file(backup_path, request.file_name, restore_target)
    return {"status": "restored", "file": request.file_name}


app.mount("/static", StaticFiles(directory="static"), name="static")


