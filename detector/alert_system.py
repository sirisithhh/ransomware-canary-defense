"""
========================================================
detector/alert_system.py  —  ALERT & INCIDENT REPORTING
========================================================
Person 4 Responsibility: Alert system + Incident Report

When a canary file is touched:
  1. Print a colour-coded terminal alert (using colorama)
  2. Attempt an optional system beep
  3. Log to detector.log
  4. Generate a JSON incident report in logs/

INCIDENT REPORT FORMAT (JSON):
  {
    "timestamp"         : ISO-8601 string,
    "event_type"        : "MODIFIED" | "DELETED" | "RENAMED" ...,
    "canary_path"       : "/abs/path/to/canary.txt",
    "simulator_pid"     : 12345 | null,
    "kill_result"       : { ... },
    "files_encrypted"   : 3,
    "files_saved"       : 15,
    "detection_latency_ms" : 412.5,
    "verdict"           : "RANSOMWARE_DETECTED"
  }
========================================================
"""

import os
import sys
import json
import time
import logging
from datetime import datetime, timezone
from typing import Optional

# colorama for cross-platform terminal colours
try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    _HAS_COLOR = True
except ImportError:
    _HAS_COLOR = False
    # Stub out colour codes so code runs without colorama
    class _Stub:
        def __getattr__(self, _): return ""
    Fore = Style = _Stub()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.constants import DETECTOR_LOG, INCIDENT_LOG, LOG_DIR

logger = logging.getLogger("AlertSystem")


def _beep() -> None:
    """Attempt to emit a system beep (best-effort, no crash if unavailable)."""
    try:
        import winsound
        winsound.Beep(1000, 500)  # 1kHz for 500ms
        return
    except ImportError:
        pass
    try:
        # Linux / macOS
        os.system("printf '\\a'")
    except Exception:
        pass


def print_alert(event_type: str, canary_path: str) -> None:
    """Print a large, coloured, hard-to-miss terminal alert."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    print("\n" + Fore.RED + "█" * 60)
    print(Fore.RED + Style.BRIGHT + "  🚨  RANSOMWARE ALERT TRIGGERED  🚨")
    print(Fore.RED + "█" * 60)
    print(Fore.YELLOW + f"  Timestamp   : {ts}")
    print(Fore.YELLOW + f"  Event Type  : {event_type}")
    print(Fore.YELLOW + f"  Canary File : {canary_path}")
    print(Fore.CYAN   + "  Action      : Identifying and killing simulator process...")
    print(Fore.RED + "█" * 60 + Style.RESET_ALL + "\n")
    _beep()


def print_kill_result(kill_result: dict) -> None:
    """Print the outcome of the kill attempt."""
    success = kill_result.get("success", False)
    color   = Fore.GREEN if success else Fore.RED
    symbol  = "✅" if success else "❌"
    print(color + f"  {symbol}  Kill result: {kill_result}")
    print(Style.RESET_ALL)


def generate_incident_report(
    event_type       : str,
    canary_path      : str,
    simulator_pid    : Optional[int],
    kill_result      : dict,
    files_encrypted  : int,
    files_saved      : int,
    detection_start  : float,   # time.time() when canary was first detected
) -> dict:
    """
    Build and persist a JSON incident report.

    Parameters
    ----------
    detection_start : float
        time.time() value captured at the moment the canary event fired.
        Used to compute detection latency.

    Returns
    -------
    dict  (also written to logs/incident_report.json)
    """
    latency_ms = round((time.time() - detection_start) * 1000, 1)

    report = {
        "timestamp"            : datetime.now(timezone.utc).isoformat(),
        "event_type"           : event_type,
        "canary_path"          : canary_path,
        "simulator_pid"        : simulator_pid,
        "kill_result"          : kill_result,
        "files_encrypted"      : files_encrypted,
        "files_saved"          : files_saved,
        "detection_latency_ms" : latency_ms,
        "verdict"              : "RANSOMWARE_DETECTED",
        "mitre_technique"      : "T1486 - Data Encrypted for Impact",
    }

    os.makedirs(LOG_DIR, exist_ok=True)
    with open(INCIDENT_LOG, "w") as f:
        json.dump(report, f, indent=2)

    logger.critical(
        f"Incident report saved → {INCIDENT_LOG}  "
        f"(latency={latency_ms}ms, killed={kill_result.get('success')})"
    )
    return report


def print_incident_summary(report: dict) -> None:
    """Print a nicely formatted summary of the incident report."""
    print(Fore.CYAN + "\n" + "=" * 60)
    print(Fore.CYAN + Style.BRIGHT + "  INCIDENT REPORT SUMMARY")
    print(Fore.CYAN + "=" * 60)
    for k, v in report.items():
        if k == "kill_result":
            continue  # printed separately
        print(f"  {Fore.WHITE}{k:<28}{Fore.YELLOW}{v}")
    print(Fore.CYAN + "=" * 60 + Style.RESET_ALL + "\n")
