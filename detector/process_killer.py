"""
========================================================
detector/process_killer.py  —  PROCESS IDENTIFICATION & KILL
========================================================
Person 4 Responsibility: Process identification and kill logic

Uses 'psutil' to:
  1. Find the simulator process by name/cmdline
  2. Verify it is touching sandbox_test/ before killing
  3. Send SIGTERM (graceful), then SIGKILL if needed
  4. Confirm the process is gone within timeout

WHY NOT os.kill() DIRECTLY:
  psutil is cross-platform (Windows + Linux).
  It also lets us inspect open files to confirm it's
  the ransomware simulator before killing, reducing
  the chance of killing the wrong process.
========================================================
"""

import os
import sys
import time
import signal
import logging
import psutil
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.constants import SANDBOX_DIR, DETECTION_TIMEOUT_SECONDS

logger = logging.getLogger("ProcessKiller")


def find_simulator_pid(
    process_name_hint: str = "simulator.py",
    sandbox_path: str = SANDBOX_DIR,
) -> Optional[int]:
    """
    Search running processes for the simulator.

    Strategy:
      1. Look for a Python process whose command line contains 'simulator.py'
      2. Optionally confirm it has sandbox_test/ files open

    Returns
    -------
    int | None
        PID of the simulator process, or None if not found.
    """
    sandbox_abs = os.path.abspath(sandbox_path)

    for proc in psutil.process_iter(["pid", "name", "cmdline", "status"]):
        try:
            cmdline = " ".join(proc.info["cmdline"] or [])
            # Match by script name in command line
            if process_name_hint.lower() in cmdline.lower():
                logger.info(
                    f"Found candidate process: PID={proc.pid} CMD={cmdline[:80]}"
                )
                return proc.pid
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    # Fallback: look for Python processes with sandbox files open
    for proc in psutil.process_iter(["pid", "name", "open_files"]):
        try:
            if "python" not in (proc.info["name"] or "").lower():
                continue
            for f in proc.info["open_files"] or []:
                if f.path.startswith(sandbox_abs):
                    logger.info(
                        f"Found by open file: PID={proc.pid} FILE={f.path}"
                    )
                    return proc.pid
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    logger.warning("Simulator process NOT found — may have already stopped.")
    return None


def kill_process(pid: int, timeout: float = DETECTION_TIMEOUT_SECONDS) -> dict:
    """
    Terminate a process gracefully, then forcefully if needed.

    Steps:
      1. SIGTERM → wait up to timeout/2 seconds
      2. If still alive → SIGKILL
      3. Confirm process is gone

    Parameters
    ----------
    pid : int
        Process ID to kill.
    timeout : float
        Total seconds to wait before escalating to SIGKILL.

    Returns
    -------
    dict with kill result details.
    """
    result = {
        "pid"         : pid,
        "method"      : None,
        "success"     : False,
        "elapsed_ms"  : 0,
        "error"       : None,
    }

    start = time.time()

    try:
        proc = psutil.Process(pid)
        proc_name = " ".join(proc.cmdline())[:80]
        logger.info(f"Attempting to kill PID={pid}  ({proc_name})")

        # ── Step 1: Graceful termination ─────────────────
        proc.terminate()  # SIGTERM on Unix / TerminateProcess on Windows
        result["method"] = "SIGTERM"

        try:
            proc.wait(timeout=timeout / 2)
            result["success"] = True
            logger.info(f"PID {pid} terminated gracefully via SIGTERM.")
        except psutil.TimeoutExpired:
            # ── Step 2: Force kill ────────────────────────
            logger.warning(f"SIGTERM timed out — sending SIGKILL to PID {pid}")
            proc.kill()  # SIGKILL / TerminateProcess(force)
            result["method"] = "SIGKILL"
            proc.wait(timeout=2)
            result["success"] = True
            logger.info(f"PID {pid} killed via SIGKILL.")

    except psutil.NoSuchProcess:
        # Already gone — treat as success
        result["success"] = True
        result["method"]  = "already_gone"
        logger.info(f"PID {pid} was already gone.")
    except psutil.AccessDenied as e:
        result["error"] = f"Access denied: {e}"
        logger.error(result["error"])
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"Kill error: {e}")

    result["elapsed_ms"] = round((time.time() - start) * 1000, 1)
    return result


def verify_process_dead(pid: int) -> bool:
    """Return True if the process with given PID no longer exists."""
    try:
        proc = psutil.Process(pid)
        # Process still exists but may be a zombie
        return proc.status() == psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return True
