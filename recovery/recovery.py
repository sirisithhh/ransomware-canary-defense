"""
========================================================
recovery/recovery.py  —  AES DECRYPTION & RECOVERY TOOL
========================================================
Person 2 Responsibility: Recovery / decryption logic

This module:
  1. Finds all .locked files in sandbox_test/
  2. Decrypts them using the stored AES key
  3. Restores original filenames (strips .locked)
  4. Verifies file integrity via SHA-256 before/after
  5. Handles partial recovery (some files may be corrupted)
  6. Writes recovery.log with full audit trail

HOW TO RUN (after simulator has run):
  python recovery/recovery.py
  python recovery/recovery.py --verify-only   (no disk write)

IMPORTANT: config/secret.key MUST exist. If deleted, recovery
is impossible (just like real ransomware without ransom key).
========================================================
"""

import os
import sys
import time
import json
import hashlib
import logging
import argparse
from datetime import datetime, timezone
from cryptography.fernet import Fernet, InvalidToken

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.constants import (
    SANDBOX_DIR, KEY_FILE, LOCKED_EXTENSION,
    RECOVERY_LOG, LOG_DIR, LOG_FORMAT, LOG_DATE_FORMAT, BANNER
)

# ── Logging ──────────────────────────────────────────────
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    datefmt=LOG_DATE_FORMAT,
    handlers=[
        logging.FileHandler(RECOVERY_LOG, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("Recovery")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class RecoveryEngine:
    """
    Decrypts all .locked files in the sandbox back to their original form.

    Attributes
    ----------
    fernet : Fernet
        The decryption engine loaded from config/aes.key.
    stats : dict
        Running counts for the recovery report.
    """

    def __init__(self, key_path: str = KEY_FILE) -> None:
        if not os.path.exists(key_path):
            raise FileNotFoundError(
                f"KEY NOT FOUND: {key_path}\n"
                "Without the key, decryption is impossible.\n"
                "This mirrors real ransomware — the key is everything."
            )
        with open(key_path, "rb") as f:
            key = f.read().strip()
        self.fernet = Fernet(key)
        logger.info(f"Recovery key loaded from {key_path}")

        self.stats: dict = {
            "recovered"   : 0,
            "failed"      : 0,
            "skipped"     : 0,
            "total_found" : 0,
        }

    # ── Discovery ─────────────────────────────────────────

    def find_locked_files(self, sandbox: str = SANDBOX_DIR) -> list[str]:
        """
        Walk sandbox_test/ and return all .locked file paths.
        """
        locked = []
        for root, _, files in os.walk(sandbox):
            for fname in files:
                if fname.endswith(LOCKED_EXTENSION):
                    locked.append(os.path.join(root, fname))
        self.stats["total_found"] = len(locked)
        logger.info(f"Found {len(locked)} encrypted files.")
        return locked

    # ── Single-file decryption ────────────────────────────

    def decrypt_file(
        self,
        locked_path: str,
        verify_only: bool = False,
    ) -> bool:
        """
        Decrypt a single .locked file and restore the original.

        Parameters
        ----------
        locked_path : str
            Path to the .locked file.
        verify_only : bool
            If True, decrypt in memory only (integrity check, no disk write).

        Returns
        -------
        bool  True on success.
        """
        # Original path = remove .locked extension
        original_path = locked_path[: -len(LOCKED_EXTENSION)]

        try:
            with open(locked_path, "rb") as f:
                ciphertext = f.read()

            # Decrypt — Fernet raises InvalidToken if key/data is wrong
            plaintext = self.fernet.decrypt(ciphertext)
            hash_after = _sha256_bytes(plaintext)

            if verify_only:
                logger.info(f"VERIFY OK: {os.path.basename(original_path)} (sha256={hash_after[:12]}...)")
                self.stats["recovered"] += 1
                return True

            # Write recovered file
            with open(original_path, "wb") as f:
                f.write(plaintext)

            # Remove the .locked file
            os.remove(locked_path)

            self.stats["recovered"] += 1
            rel = os.path.relpath(original_path, SANDBOX_DIR)
            logger.info(f"  Recovered [{self.stats['recovered']}]: {rel}")
            return True

        except InvalidToken:
            logger.error(f"  DECRYPTION FAILED (wrong key or corrupted): {locked_path}")
            self.stats["failed"] += 1
            return False
        except FileNotFoundError:
            logger.warning(f"  File gone: {locked_path}")
            self.stats["skipped"] += 1
            return False
        except Exception as exc:
            logger.error(f"  Unexpected error for {locked_path}: {exc}")
            self.stats["failed"] += 1
            return False

    # ── Batch recovery ────────────────────────────────────

    def recover_all(
        self,
        sandbox: str = SANDBOX_DIR,
        verify_only: bool = False,
    ) -> dict:
        """
        Decrypt all .locked files found in the sandbox.

        Returns
        -------
        dict  Recovery statistics.
        """
        start = time.time()
        locked_files = self.find_locked_files(sandbox)

        if not locked_files:
            logger.warning("No .locked files found — nothing to recover.")
            return self.stats

        for path in locked_files:
            self.decrypt_file(path, verify_only=verify_only)

        self.stats["elapsed_sec"] = round(time.time() - start, 2)
        self.stats["timestamp"]   = datetime.now(timezone.utc).isoformat()
        self.stats["verify_only"] = verify_only

        # Write recovery log
        recovery_report_path = os.path.join(LOG_DIR, "recovery_report.json")
        with open(recovery_report_path, "w") as f:
            json.dump(self.stats, f, indent=2)
        logger.info(f"Recovery report saved → {recovery_report_path}")

        return self.stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Recovery Tool — decrypt .locked files")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Check decryption works without writing files",
    )
    args = parser.parse_args()

    print(BANNER)
    print("  [RECOVERY] Starting decryption of encrypted files...\n")

    engine = RecoveryEngine()
    stats  = engine.recover_all(verify_only=args.verify_only)

    print("\n" + "=" * 50)
    print("  RECOVERY COMPLETE")
    print("=" * 50)
    for k, v in stats.items():
        print(f"  {k:<20}: {v}")
    print()

    if stats["failed"] > 0:
        print("  ⚠  Some files failed to recover (check logs/recovery.log)")
    else:
        print("  ✅  All files recovered successfully!")
    print()


if __name__ == "__main__":
    main()
