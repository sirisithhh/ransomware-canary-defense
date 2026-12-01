"""
========================================================
run_demo.py  —  AUTOMATED DEMO RUNNER
========================================================
HOW TO RUN (from the project root):
  python run_demo.py

Runs the COMPLETE end-to-end demo in a SINGLE terminal:
  Phase 0: Setup  — generate sample files + canary files
  Phase 1: Defend — start the detector daemon in a thread
  Phase 2: Attack — start the simulator in a separate thread
  Phase 3: Detect — monitor detects canary, kills simulator
  Phase 4: Recover — decrypt all .locked files

Perfect for a quick live demonstration.
The detector and simulator run concurrently via threads.

SAFETY: Because both share the same process, the detector
can directly set a threading.Event to stop the simulator
WITHOUT needing to kill the entire Python process.
========================================================
"""

import os
import sys
import time
import logging
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.constants import (
    SANDBOX_DIR, LOG_DIR, LOG_FORMAT, LOG_DATE_FORMAT, BANNER
)

# ── Logging ──────────────────────────────────────────────
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    datefmt=LOG_DATE_FORMAT,
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "demo.log"), encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("Demo")


def phase_banner(num: int, title: str) -> None:
    print(f"\n{'='*60}")
    print(f"  PHASE {num}: {title.upper()}")
    print(f"{'='*60}\n")
    time.sleep(0.5)


def run_demo() -> None:
    print(BANNER)
    print("  Automated end-to-end demo\n")
    print("  Setup -> Defend -> Attack -> Detect -> Recover, all automatic.\n")

    # ─────────────────────────────────────────────────────
    # PHASE 0 — Setup
    # ─────────────────────────────────────────────────────
    phase_banner(0, "Setup — Generate Files")

    from utils.generate_samples import generate_samples
    generate_samples()

    # ─────────────────────────────────────────────────────
    # PHASE 1 — Place Canary Files
    # ─────────────────────────────────────────────────────
    phase_banner(1, "Defence — Place Canary Files")

    from detector.canary_generator import place_canary_files
    manifest = place_canary_files()
    print(f"\n  ✅  {len(manifest)} canary sentinels deployed.\n")
    time.sleep(1)

    # ─────────────────────────────────────────────────────
    # PHASE 2 — Start Detector (background thread)
    # ─────────────────────────────────────────────────────
    phase_banner(2, "Defence — Monitoring Daemon Active")

    from detector.monitor       import CanaryMonitor
    from detector.process_killer import kill_process
    from detector.alert_system  import (
        print_alert, generate_incident_report, print_incident_summary
    )
    from simulator.file_enumerator import FileEnumerator

    # Shared state
    stop_event      = threading.Event()   # tells simulator to stop
    alert_info      = {}                  # filled by canary callback
    alert_fired_evt = threading.Event()

    def on_canary(event_type, canary_path):
        alert_info["event_type"]    = event_type
        alert_info["canary_path"]   = canary_path
        alert_info["detect_time"]   = time.time()
        stop_event.set()            # Signal simulator to halt
        alert_fired_evt.set()

    monitor = CanaryMonitor(manifest, on_alert=on_canary, watch_dir=SANDBOX_DIR)
    monitor.start()
    print("  👁  Canary monitor running. Waiting for ransomware...\n")
    time.sleep(1)

    # ─────────────────────────────────────────────────────
    # PHASE 3 — Start Simulator (background thread)
    # ─────────────────────────────────────────────────────
    phase_banner(3, "Attack — Ransomware Simulator Starting")

    sim_stats = {}

    def run_simulator_thread():
        from simulator.file_enumerator import FileEnumerator
        from simulator.encryptor       import AESEncryptor

        enumerator = FileEnumerator()
        targets    = enumerator.enumerate_target_files()
        encryptor  = AESEncryptor()
        result     = encryptor.encrypt_batch(targets, stop_event=stop_event)
        sim_stats.update(result)

    sim_thread = threading.Thread(target=run_simulator_thread, daemon=True, name="Simulator")
    sim_thread.start()
    print("  💀  Simulator encrypting files...\n")

    # ─────────────────────────────────────────────────────
    # PHASE 4 — Wait for Detection
    # ─────────────────────────────────────────────────────
    phase_banner(4, "Detection & Response")

    # Wait for the canary to fire (up to 60s)
    detected = alert_fired_evt.wait(timeout=60)
    if not detected:
        print("  ⚠  No canary triggered within 60s. Demo may need sample files re-generated.\n")
        monitor.stop()
        return

    print_alert(alert_info["event_type"], alert_info["canary_path"])

    # Give simulator thread a moment to halt
    sim_thread.join(timeout=3)

    # ── Count file damage ─────────────────────────────────
    enum = FileEnumerator()
    counts = enum.count_remaining()

    report = generate_incident_report(
        event_type      = alert_info["event_type"],
        canary_path     = alert_info["canary_path"],
        simulator_pid   = None,   # Same process, no external PID
        kill_result     = {"method": "threading.Event", "success": True},
        files_encrypted = counts["encrypted"],
        files_saved     = counts["plain"],
        detection_start = alert_info["detect_time"],
    )
    print_incident_summary(report)
    monitor.stop()

    # ─────────────────────────────────────────────────────
    # PHASE 5 — Recovery
    # ─────────────────────────────────────────────────────
    phase_banner(5, "Recovery — Decrypting Files")

    from recovery.recovery import RecoveryEngine
    engine = RecoveryEngine()
    stats  = engine.recover_all()

    print(f"\n  ✅  Recovery complete: {stats['recovered']} files restored.\n")

    # ─────────────────────────────────────────────────────
    # FINAL SUMMARY
    # ─────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  DEMO COMPLETE — SUMMARY")
    print("=" * 60)
    print(f"  Files encrypted by 'ransomware'  : {counts['encrypted']}")
    print(f"  Files saved (canary stopped it)  : {counts['plain']}")
    print(f"  Detection latency                : {report['detection_latency_ms']} ms")
    print(f"  Files recovered                  : {stats['recovered']}")
    print(f"  Log files in                     : {LOG_DIR}/")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run_demo()
