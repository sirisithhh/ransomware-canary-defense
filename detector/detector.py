"""
========================================================
detector/detector.py  —  CANARY DEFENCE DAEMON (MAIN)
========================================================
Person 3+4 Responsibility: Monitoring + response
========================================================
"""

import os
import sys
import time
import logging
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.constants import (
    SANDBOX_DIR,
    ACTIVITY_LOG,
    LOG_DIR,
    LOG_FORMAT,
    LOG_DATE_FORMAT,
    KILL_TIMEOUT,
    BANNER
)

from detector.canary_generator import place_canary_files, load_canary_manifest
from detector.monitor import CanaryMonitor
from detector.process_killer import find_simulator_pid, kill_process, verify_process_dead
from detector.alert_system import (
    print_alert, print_kill_result,
    generate_incident_report, print_incident_summary
)
from simulator.file_enumerator import FileEnumerator

# ── Logging ──────────────────────────────────────────────
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    datefmt=LOG_DATE_FORMAT,
    handlers=[
        logging.FileHandler(ACTIVITY_LOG, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger("Detector")

# ── Shared state ─────────────────────────────────────────
_alert_event_type: str = ""
_alert_canary_path: str = ""
_alert_timestamp: float = 0.0
_alert_fired = threading.Event()


def _on_canary_alert(event_type: str, canary_path: str) -> None:
    global _alert_event_type, _alert_canary_path, _alert_timestamp
    _alert_event_type = event_type
    _alert_canary_path = canary_path
    _alert_timestamp = time.time()
    _alert_fired.set()


def run_detector(daemon_mode: bool = False) -> None:
    print(BANNER)
    print("  [DETECTOR] Initialising canary-based defence system...\n")

    # Step 1: Place canaries
    logger.info("Placing canary files...")
    manifest = place_canary_files()
    print(f"  ✅  {len(manifest)} canary files placed in sandbox_test/\n")

    # Step 2: Start monitor
    monitor = CanaryMonitor(
        canary_manifest=manifest,
        on_alert=_on_canary_alert,
        watch_dir=SANDBOX_DIR,
    )

    monitor.start()
    print("  👁  Monitoring active. Waiting for ransomware activity...\n")
    print("  (Start the simulator in another terminal now)\n")

    # Step 3: Wait for alert
    _alert_fired.wait()
    detection_time = _alert_timestamp

    # Step 4: Alert
    print_alert(_alert_event_type, _alert_canary_path)

    # Step 5: Find simulator PID
    logger.info("Searching for simulator process...")
    sim_pid = find_simulator_pid()

    if sim_pid:
        print(f"  🎯  Simulator process found: PID = {sim_pid}\n")
    else:
        print("  ⚠  Could not identify simulator PID (may have finished).\n")

    # Step 6: Kill process
    kill_result = {}

    if sim_pid:
        kill_result = kill_process(sim_pid, timeout=KILL_TIMEOUT)
        print_kill_result(kill_result)

        if verify_process_dead(sim_pid):
            print(f"  ✅  PID {sim_pid} confirmed dead.\n")
        else:
            print(f"  ⚠  PID {sim_pid} may still be running!\n")

    # Step 7: File stats
    enumerator = FileEnumerator()
    file_counts = enumerator.count_remaining()

    files_encrypted = file_counts["encrypted"]
    files_saved = file_counts["plain"]

    # Step 8: Incident report
    report = generate_incident_report(
        event_type=_alert_event_type,
        canary_path=_alert_canary_path,
        simulator_pid=sim_pid,
        kill_result=kill_result,
        files_encrypted=files_encrypted,
        files_saved=files_saved,
        detection_start=detection_time,
    )

    print_incident_summary(report)

    # Step 9: Stop monitor
    monitor.stop()

    print("  [DETECTOR] Response complete. Check logs/activity.log\n")


if __name__ == "__main__":
    run_detector()