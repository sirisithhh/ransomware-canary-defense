import time

from detector.canary_generator import place_canary_files
from detector.monitor import CanaryMonitor


def test_canary_modification_is_detected_within_two_seconds(sandbox):
    manifest = place_canary_files()
    canary = next(iter(manifest))
    hits = []

    monitor = CanaryMonitor(
        manifest,
        on_alert=lambda kind, path: hits.append((kind, path)),
        watch_dir=str(sandbox),
    )
    monitor.start()
    try:
        time.sleep(0.3)  # let the observer attach
        started = time.time()
        with open(canary, "a") as fh:
            fh.write("encrypted!")

        assert monitor.wait_for_detection(timeout=2.0), "canary hit not detected in 2s"
        assert time.time() - started < 2.0
        assert hits and hits[0][1] == canary
    finally:
        monitor.stop()


def test_touching_a_normal_file_does_not_alert(sandbox):
    manifest = place_canary_files()
    monitor = CanaryMonitor(manifest, on_alert=lambda *_: None, watch_dir=str(sandbox))
    monitor.start()
    try:
        time.sleep(0.3)
        (sandbox / "notes.txt").write_text("edited by a human")

        assert monitor.wait_for_detection(timeout=1.0) is False
    finally:
        monitor.stop()
