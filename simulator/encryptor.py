"""
========================================================
 AES ENCRYPTION MODULE
========================================================
"""

import os
import sys
import time
import logging

from typing import Optional

from cryptography.fernet import Fernet

sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from config.constants import (
    KEY_FILE,
    LOCKED_EXTENSION,
    ENCRYPTION_DELAY_SECONDS,
    SANDBOX_DIR,
    LOG_DIR,
)

logger = logging.getLogger("Encryptor")


class AESEncryptor:

    def __init__(
        self,
        key_path: str = KEY_FILE,
    ) -> None:

        self.key_path = key_path

        self.fernet = self._load_or_generate_key()

        self._encrypted_count = 0
        self._failed_count = 0

    # ─────────────────────────────────────────────────────

    def _load_or_generate_key(self) -> Fernet:

        os.makedirs(
            os.path.dirname(self.key_path),
            exist_ok=True,
        )

        if os.path.exists(self.key_path):

            with open(self.key_path, "rb") as f:
                key = f.read().strip()

        else:

            key = Fernet.generate_key()

            with open(self.key_path, "wb") as f:
                f.write(key)

        return Fernet(key)

    # ─────────────────────────────────────────────────────

    def get_key_hex(self) -> str:

        with open(self.key_path, "rb") as f:
            return f.read().strip().decode()

    # ─────────────────────────────────────────────────────

    def encrypt_file(
        self,
        filepath: str,
        dry_run: bool = False,
        delay: float = ENCRYPTION_DELAY_SECONDS,
    ) -> Optional[str]:

        sandbox_abs = os.path.abspath(SANDBOX_DIR)

        file_abs = os.path.abspath(filepath)

        # commonpath (not startswith) so a sibling such as
        # "sandbox_test_evil/" can never pass the sandbox check.
        try:
            inside = os.path.commonpath([file_abs, sandbox_abs]) == sandbox_abs
        except ValueError:  # different drives on Windows
            inside = False

        if not inside:

            logger.error(
                f"REFUSED outside sandbox: {filepath}"
            )

            return None

        if filepath.endswith(LOCKED_EXTENSION):

            logger.warning(
                f"Already encrypted: {filepath}"
            )

            return None

        locked_path = filepath + LOCKED_EXTENSION

        try:

            with open(filepath, "rb") as f:
                plaintext = f.read()

            ciphertext = self.fernet.encrypt(plaintext)

            if not dry_run:

                with open(locked_path, "wb") as f:
                    f.write(ciphertext)

                os.remove(filepath)

            self._encrypted_count += 1

            logger.info(
                f"Encrypted: "
                f"{os.path.basename(filepath)}"
            )

        except Exception as exc:

            logger.error(
                f"Encryption failed: {exc}"
            )

            self._failed_count += 1

            return None

        time.sleep(delay)

        return locked_path

    # ─────────────────────────────────────────────────────

    def encrypt_batch(
        self,
        file_list: list[str],
        dry_run: bool = False,
        stop_event=None,
    ) -> dict[str, int]:

        logger.info(
            f"Starting batch encryption "
            f"({len(file_list)} files)"
        )

        for filepath in file_list:

            if stop_event and stop_event.is_set():

                logger.warning(
                    "Stop event received."
                )

                break

            self.encrypt_file(
                filepath,
                dry_run=dry_run,
            )

        return {
            "encrypted": self._encrypted_count,
            "failed": self._failed_count,
        }

    # ─────────────────────────────────────────────────────

    @property
    def stats(self) -> dict[str, int]:

        return {
            "encrypted": self._encrypted_count,
            "failed": self._failed_count,
        }


if __name__ == "__main__":

    print("\nAES Encryptor initialized successfully.\n")