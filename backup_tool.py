import os
import json
import tarfile
import hashlib
import logging
from datetime import datetime

logging.basicConfig(
    filename="backup.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def load_config(path="config.json"):
    with open(path, "r") as f:
        return json.load(f)

def create_backup(source_dir, backup_dir):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"backup_{timestamp}.tar.gz"
    backup_path = os.path.join(backup_dir, backup_name)

    with tarfile.open(backup_path, "w:gz") as tar:
        tar.add(source_dir, arcname=os.path.basename(source_dir))

    return backup_path

def calculate_checksum(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def save_checksum(backup_path, checksum):
    checksum_path = backup_path + ".sha256"
    with open(checksum_path, "w") as f:
        f.write(checksum)


def verify_backup(backup_path):
    checksum_path = backup_path + ".sha256"
    if not os.path.exists(checksum_path):
        return False

    with open(checksum_path, "r") as f:
        saved_checksum = f.read().strip()

    current_checksum = calculate_checksum(backup_path)
    return saved_checksum == current_checksum


def list_archive_contents(backup_path):
    with tarfile.open(backup_path, "r:gz") as tar:
        return tar.getnames()

def restore_backup(backup_path, restore_dir):
    with tarfile.open(backup_path, "r:gz") as tar:
        tar.extractall(path=restore_dir)

def restore_single_file(backup_path, file_name, restore_dir):
    with tarfile.open(backup_path, "r:gz") as tar:
        tar.extract(file_name, path=restore_dir)


def cleanup_old_backups(backup_dir, keep_last=5):
    backups = sorted([
        f for f in os.listdir(backup_dir)
        if f.startswith("backup_") and f.endswith(".tar.gz")
    ])

    if len(backups) <= keep_last:
        return

    to_delete = backups[:-keep_last]
    for old_backup in to_delete:
        os.remove(os.path.join(backup_dir, old_backup))
        checksum_file = os.path.join(backup_dir, old_backup + ".sha256")
        if os.path.exists(checksum_file):
            os.remove(checksum_file)
        logging.info(f"Deleted old backup: {old_backup}")


def main():
    config = load_config()
    source_dir = config["source_dir"]
    backup_dir = config["backup_dir"]
    keep_last = config["keep_last"]

    backup_path = create_backup(source_dir, backup_dir)
    checksum = calculate_checksum(backup_path)
    save_checksum(backup_path, checksum)

    logging.info(f"Backup created: {backup_path}")

    if verify_backup(backup_path):
        logging.info("Backup verified successfully")
    else:
        logging.error("ERROR: checksum mismatch!")

    cleanup_old_backups(backup_dir, keep_last)

if __name__ == "__main__":
    main()
