"""
========================================================
detector/monitor.py  —  CANARY FILE MONITORING DAEMON
========================================================
Person 3 Responsibility: File monitoring daemon

Uses the 'watchdog' library to receive OS-level file
system events. watchdog uses:
  - ReadDirectoryChangesW on Windows
  - inotify on Linux
  - FSEvents on macOS

Events detected:
  - FileOpenedEvent  (requires watchdog >= 3.0 on Linux)
  - FileModifiedEvent
  - FileMovedEvent  (rename = ransomware behaviour)
  - FileDeletedEvent

When a canary file path appears in any event, the
AlertSystem is triggered immediately.
========================================================
"""

import os
import sys
import time
import logging
import threading
from watchdog.observers import Observer
from watchdog.events    import (
    FileSystemEventHandler,
    FileModifiedEvent,
    FileDeletedEvent,
    FileMovedEvent,
    FileCreatedEvent,
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.constants import SANDBOX_DIR, DETECTION_TIMEOUT_SECONDS

logger = logging.getLogger("Monitor")


class CanaryEventHandler(FileSystemEventHandler):
    """
    Watchdog event handler that fires when canary files are touched.

    Parameters
    ----------
    canary_paths : set[str]
        Absolute paths of all placed canary files.
    alert_callback : callable
        Function called with (event_type, path) when a canary is hit.
    """

    def __init__(self, canary_paths: set[str], alert_callback) -> None:
        super().__init__()
        # Normalise to lowercase on Windows for case-insensitive compare
        self.canary_paths = {os.path.normcase(p) for p in canary_paths}
        self.alert_callback = alert_callback
        self._alerted = False  # Only alert once per run

    def _is_canary(self, path: str) -> bool:
        return os.path.normcase(os.path.abspath(path)) in self.canary_paths

    def _handle(self, event_type: str, path: str) -> None:
        if self._alerted:
            return
        if self._is_canary(path):
            self._alerted = True
            logger.critical(f"🚨 CANARY HIT  [{event_type}]  {path}")
            self.alert_callback(event_type, path)

    # ── Watchdog callbacks ───────────────────────────────

    def on_modified(self, event):
        if not event.is_directory:
            self._handle("MODIFIED", event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self._handle("DELETED", event.src_path)

    def on_moved(self, event):
        # Ransomware typically renames files — catch src path
        if not event.is_directory:
            self._handle("RENAMED", event.src_path)

    def on_created(self, event):
        # A new file with a canary name is suspicious
        if not event.is_directory:
            self._handle("CREATED", event.src_path)


class CanaryMonitor:
    """
    Starts the watchdog observer over sandbox_test/ and listens
    for canary file events in a background thread.

    Usage
    -----
    monitor = CanaryMonitor(canary_manifest, on_alert_callback)
    monitor.start()
    # ... (main program runs) ...
    monitor.stop()
    """

    def __init__(
        self,
        canary_manifest: dict[str, str],   # {path: hash}
        on_alert,                           # callable(event_type, path)
        watch_dir: str = SANDBOX_DIR,
    ) -> None:
        self.canary_manifest = canary_manifest
        self.on_alert        = on_alert
        self.watch_dir       = watch_dir
        self._observer: Observer = None
        self._detection_event = threading.Event()

    def start(self) -> None:
        """Start the watchdog observer in a background thread."""
        handler = CanaryEventHandler(
            canary_paths=set(self.canary_manifest.keys()),
            alert_callback=self._internal_alert,
        )
        self._observer = Observer()
        self._observer.schedule(handler, self.watch_dir, recursive=True)
        self._observer.start()
        logger.info(f"Monitor started on: {self.watch_dir}")
        logger.info(f"Watching {len(self.canary_manifest)} canary files.")

    def _internal_alert(self, event_type: str, path: str) -> None:
        """Relay alert to caller and set detection event."""
        self._detection_event.set()
        self.on_alert(event_type, path)

    def wait_for_detection(self, timeout: float = None) -> bool:
        """
        Block until a canary event is detected or timeout expires.

        Returns True if detection occurred, False if timed out.
        """
        return self._detection_event.wait(timeout=timeout)

    def stop(self) -> None:
        """Cleanly stop the watchdog observer."""
        if self._observer and self._observer.is_alive():
            self._observer.stop()
            self._observer.join(timeout=3)
            logger.info("Monitor stopped.")

    @property
    def detected(self) -> bool:
        return self._detection_event.is_set()
