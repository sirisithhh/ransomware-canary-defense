"""
========================================================
 SAFE FILE ENUMERATOR
========================================================
"""

import os
import logging
from typing import Optional

from config.constants import (
    SANDBOX_DIR,
    LOCKED_EXTENSION,
    CANARY_FILENAMES,
    MAX_FILES_ALLOWED,
)

logger = logging.getLogger("FileEnumerator")


class FileEnumerator:

    def __init__(
        self,
        sandbox_path: str = SANDBOX_DIR,
        extra_skip_names: Optional[list[str]] = None,
    ) -> None:

        self.sandbox_path = os.path.abspath(sandbox_path)

        self.skip_extensions = {
            LOCKED_EXTENSION,
            ".key",
            ".log",
        }

        self.skip_names = set()

        if extra_skip_names:
            self.skip_names.update(extra_skip_names)

        self._validate_sandbox()

    # ─────────────────────────────────────────────────────

    def _validate_sandbox(self) -> None:

        if not os.path.isdir(self.sandbox_path):

            raise FileNotFoundError(
                f"Sandbox not found: {self.sandbox_path}\n"
                "Run generate_samples.py first!"
            )

    # ─────────────────────────────────────────────────────

    def _is_inside_sandbox(self, filepath: str) -> bool:

        abs_path = os.path.abspath(filepath)

        try:
            common = os.path.commonpath(
                [abs_path, self.sandbox_path]
            )

            return common == self.sandbox_path

        except ValueError:
            return False

    # ─────────────────────────────────────────────────────

    def _should_skip(
        self,
        filename: str,
        filepath: str,
    ) -> bool:

        if not self._is_inside_sandbox(filepath):
            return True

        if filename in self.skip_names:
            return True

        _, ext = os.path.splitext(filename)

        if ext.lower() in self.skip_extensions:
            return True

        if filename.startswith("."):
            return True

        return False

    # ─────────────────────────────────────────────────────

    def enumerate_target_files(self) -> list[str]:

        targets = []

        for root, dirs, files in os.walk(self.sandbox_path):

            dirs[:] = [
                d for d in dirs
                if self._is_inside_sandbox(
                    os.path.join(root, d)
                )
            ]

            for filename in files:

                filepath = os.path.join(root, filename)

                if self._should_skip(
                    filename,
                    filepath,
                ):
                    continue

                targets.append(filepath)

                logger.info(
                    f"Target queued: "
                    f"{os.path.relpath(filepath, self.sandbox_path)}"
                )

                if len(targets) >= MAX_FILES_ALLOWED:

                    logger.warning(
                        f"Hit limit: {MAX_FILES_ALLOWED}"
                    )

                    return targets

        logger.info(
            f"Enumeration complete. "
            f"{len(targets)} targets found."
        )

        return targets

    # ─────────────────────────────────────────────────────

    def count_remaining(self) -> dict[str, int]:

        plain = 0
        encrypted = 0

        for root, _, files in os.walk(self.sandbox_path):

            for f in files:

                if f.endswith(LOCKED_EXTENSION):
                    encrypted += 1

                elif not f.endswith(LOCKED_EXTENSION):
                    plain += 1

        return {
            "plain": plain,
            "encrypted": encrypted,
        }


# ─────────────────────────────────────────────────────────
# TEST RUNNER
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":

    enumerator = FileEnumerator()

    files = enumerator.enumerate_target_files()

    print("\nTargets Found:\n")

    for f in files:
        print(f)

    print(f"\nTotal files found: {len(files)}\n")