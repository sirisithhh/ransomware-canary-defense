"""
========================================================
detector/canary_generator.py  —  CANARY FILE PLACEMENT
========================================================
Person 3 Responsibility: Canary file placement strategy

Canary files are decoy files placed in strategic locations.
They have no legitimate reason to be opened by any process.
When ANY file access event is detected on them, it almost
certainly means something malicious is scanning the folder.

STRATEGY:
  - Use realistic filenames that look like high-value targets
    (budget sheets, temp files, password backups)
  - Place them in MULTIPLE subdirectories so early enumeration
    is caught before encryption reaches important files
  - Record SHA-256 hash of each canary on creation
  - Hash re-checked on each access event to detect modification

WHY MULTIPLE LOCATIONS:
  Ransomware enumeration walks directories. If we put canaries
  in the ROOT and in each subdir, any enumeration path triggers
  detection early — minimising files encrypted before kill.
========================================================
"""

import os
import sys
import json
import hashlib
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.constants import (
    SANDBOX_DIR, CANARY_DIR, CANARY_FILENAMES, CANARY_SUBDIRS,
    LOG_DIR, LOG_FORMAT, LOG_DATE_FORMAT
)

logger = logging.getLogger("CanaryGenerator")

# Manifest records canary paths + their original hashes
CANARY_MANIFEST_PATH = os.path.join(CANARY_DIR, "canary_manifest.json")

# Canary file content — should look like a real document snippet
CANARY_CONTENT_TEMPLATE = (
    "CONFIDENTIAL — Internal Document\n"
    "Generated: {ts}\n"
    "Reference: CANARY-{idx:04d}\n"
    "This file is monitored. Any access will trigger an alert.\n"
    "Do not open, modify, or rename this file.\n"
)


def _sha256(filepath: str) -> str:
    """Compute SHA-256 of a file's contents."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def place_canary_files() -> dict[str, str]:
    """
    Create all canary files and return a manifest mapping
    filepath → sha256_hash.

    Files are placed in:
      sandbox_test/                   (root)
      sandbox_test/documents/
      sandbox_test/finance/
      sandbox_test/hr/

    Returns
    -------
    dict[str, str]
        {absolute_path: sha256_hash}
    """
    os.makedirs(CANARY_DIR, exist_ok=True)
    manifest: dict[str, str] = {}
    ts = datetime.now().isoformat(timespec="seconds")
    idx = 0

    for subdir in CANARY_SUBDIRS:
        # Compute the target directory
        if subdir:
            target_dir = os.path.join(SANDBOX_DIR, subdir)
        else:
            target_dir = SANDBOX_DIR

        os.makedirs(target_dir, exist_ok=True)

        # Place one canary per subdir (cycle through filenames)
        canary_name = CANARY_FILENAMES[idx % len(CANARY_FILENAMES)]
        canary_path = os.path.join(target_dir, canary_name)

        content = CANARY_CONTENT_TEMPLATE.format(ts=ts, idx=idx)
        with open(canary_path, "w", encoding="utf-8") as f:
            f.write(content)

        file_hash = _sha256(canary_path)
        manifest[canary_path] = file_hash

        logger.info(f"Canary placed: {canary_path}  (sha256={file_hash[:12]}...)")
        idx += 1

    # Persist manifest so the monitor daemon can verify hashes
    with open(CANARY_MANIFEST_PATH, "w") as f:
        json.dump(manifest, f, indent=2)
    logger.info(f"Manifest saved: {CANARY_MANIFEST_PATH}")

    return manifest


def load_canary_manifest() -> dict[str, str]:
    """Load the canary manifest from disk."""
    if not os.path.exists(CANARY_MANIFEST_PATH):
        raise FileNotFoundError(
            f"Canary manifest not found at {CANARY_MANIFEST_PATH}. "
            "Run place_canary_files() first."
        )
    with open(CANARY_MANIFEST_PATH) as f:
        return json.load(f)


def verify_canary_integrity(canary_path: str, expected_hash: str) -> bool:
    """
    Return True if canary file still matches its original hash.
    A mismatch means the file was MODIFIED — stronger evidence of attack.
    """
    if not os.path.exists(canary_path):
        logger.warning(f"Canary DELETED: {canary_path}")
        return False
    current = _sha256(canary_path)
    if current != expected_hash:
        logger.warning(f"Canary MODIFIED: {canary_path} (hash mismatch)")
        return False
    return True


if __name__ == "__main__":
    os.makedirs(LOG_DIR, exist_ok=True)
    logging.basicConfig(format=LOG_FORMAT, datefmt=LOG_DATE_FORMAT, level=logging.INFO)
    manifest = place_canary_files()
    print(f"\n✅  {len(manifest)} canary files placed.")
    for path in manifest:
        print(f"   {path}")
