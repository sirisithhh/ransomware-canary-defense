"""
========================================================
simulator/simulator.py  —  RANSOMWARE BEHAVIOUR SIMULATOR
========================================================
Person 1 Responsibility: Simulation orchestration

This is the TOP-LEVEL entry point for the simulator side.
It ties together FileEnumerator + AESEncryptor and adds:

  ✅  Confirmation banner before starting
  ✅  Dry-run mode (--dry-run flag)
  ✅  Sandbox existence check
  ✅  Inter-process stop_event hook for detector
  ✅  Timestamped logging to logs/simulator.log
  ✅  Final statistics printout

HOW TO RUN:
  python -m simulator.simulator
  python -m simulator.simulator --dry-run
========================================================
"""

import os
import sys
import time
import logging
import argparse
import threading

# ── Allow imports from project root ─────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from config.constants import (
    BANNER,
    SANDBOX_DIR,
    SIMULATOR_LOG,
    LOG_DIR,
    LOG_FORMAT,
    LOG_DATE_FORMAT,
)

from simulator.file_enumerator import FileEnumerator
from simulator.encryptor import AESEncryptor

# ── Logging setup ───────────────────────────────────────
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    datefmt=LOG_DATE_FORMAT,
    handlers=[
        logging.FileHandler(SIMULATOR_LOG, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger("Simulator")


# ────────────────────────────────────────────────────────
# CONFIRMATION PROMPT
# ────────────────────────────────────────────────────────

def confirm_execution(dry_run: bool) -> bool:

    print(BANNER)

    print("  ⚠ WARNING: This will ENCRYPT files in sandbox_test/")

    if dry_run:
        print("  ✅ DRY-RUN MODE: No files will actually be modified.\n")
    else:
        print("  🔴 LIVE MODE: Files WILL be encrypted (recoverable).\n")

    answer = input(
        "  Type YES to confirm you understand this is educational: "
    ).strip()

    return answer.upper() == "YES"


# ────────────────────────────────────────────────────────
# MAIN SIMULATION LOGIC
# ────────────────────────────────────────────────────────

def run_simulation(
    dry_run: bool = False,
    stop_event: threading.Event | None = None,
) -> dict:

    start_time = time.time()

    logger.info("=== Simulation started ===")

    # ── Verify sandbox exists ───────────────────────────

    if not os.path.exists(SANDBOX_DIR):

        logger.error(f"Sandbox directory not found: {SANDBOX_DIR}")

        return {
            "error": "Sandbox directory missing"
        }

    # ── Step 1: Enumerate files ─────────────────────────

    enumerator = FileEnumerator()

    targets = enumerator.enumerate_target_files()

    if not targets:

        logger.warning(
            "No target files found. "
            "Did you run generate_samples.py?"
        )

        return {
            "error": "No files to encrypt"
        }

    logger.info(f"Targets identified: {len(targets)} files")

    # ── Step 2: Encrypt files ───────────────────────────

    encryptor = AESEncryptor()

    logger.info(
        f"Key loaded: "
        f"{encryptor.get_key_hex()[:16]}..."
    )

    stats = encryptor.encrypt_batch(
        file_list=targets,
        dry_run=dry_run,
        stop_event=stop_event,
    )

    # ── Step 3: Calculate remaining plaintext files ────

    plain_remaining = 0

    for root, _, files in os.walk(SANDBOX_DIR):

        for file in files:

            if not file.endswith(".locked"):
                plain_remaining += 1

    # ── Final statistics ────────────────────────────────

    elapsed = round(time.time() - start_time, 2)

    result = {
        "encrypted": stats["encrypted"],
        "failed": stats["failed"],
        "total_targets": len(targets),
        "plain_remaining": plain_remaining,
        "elapsed_sec": elapsed,
        "dry_run": dry_run,
    }

    logger.info("=== Simulation finished ===")

    logger.info(f"Encrypted : {result['encrypted']}")
    logger.info(f"Failed    : {result['failed']}")
    logger.info(f"Saved     : {result['plain_remaining']} files")
    logger.info(f"Duration  : {result['elapsed_sec']}s")

    return result


# ────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ────────────────────────────────────────────────────────

def main() -> None:

    parser = argparse.ArgumentParser(
        description="Educational Ransomware Behaviour Simulator"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate without writing to disk",
    )

    parser.add_argument(
        "--no-confirm",
        action="store_true",
        help="Skip confirmation prompt",
    )

    args = parser.parse_args()

    # ── Confirmation ────────────────────────────────────

    if not args.no_confirm:

        if not confirm_execution(dry_run=args.dry_run):

            print("\nAborted by user.\n")
            sys.exit(0)

    # ── Run simulation ──────────────────────────────────

    result = run_simulation(
        dry_run=args.dry_run
    )

    # ── Final output ────────────────────────────────────

    print("\n" + "=" * 50)
    print("  SIMULATION COMPLETE")
    print("=" * 50)

    for k, v in result.items():
        print(f"  {k:<20}: {v}")

    print()


if __name__ == "__main__":
    main()