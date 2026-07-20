"""
=============================================================
  EDUCATIONAL USE ONLY — NOT FOR MALICIOUS USE
  FoSC 23CSE313 Hackathon — Problem #24
=============================================================
"""

import os

# ─────────────────────────────────────────────────────────────
# BASE PATHS
# ─────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SANDBOX_DIR = os.path.join(BASE_DIR, "sandbox_test")
CANARY_DIR = os.path.join(BASE_DIR, "canary_files")
LOG_DIR = os.path.join(BASE_DIR, "logs")

KEY_FILE = os.path.join(BASE_DIR, "config", "secret.key")

# ─────────────────────────────────────────────────────────────
# LOG FILES
# ─────────────────────────────────────────────────────────────

SIMULATOR_LOG = os.path.join(LOG_DIR, "simulator.log")
ACTIVITY_LOG = os.path.join(LOG_DIR, "activity.log")
INCIDENT_LOG = os.path.join(LOG_DIR, "incident_report.json")
RECOVERY_LOG = os.path.join(LOG_DIR, "recovery.log")

# ─────────────────────────────────────────────────────────────
# ENCRYPTION SETTINGS
# ─────────────────────────────────────────────────────────────

LOCKED_EXT = ".locked"

MAX_FILES = 50

ENCRYPT_DELAY = 0.4

# ─────────────────────────────────────────────────────────────
# COMPATIBILITY VARIABLES
# ─────────────────────────────────────────────────────────────

LOCKED_EXTENSION = LOCKED_EXT
MAX_FILES_ALLOWED = MAX_FILES
ENCRYPTION_DELAY_SECONDS = ENCRYPT_DELAY

# ─────────────────────────────────────────────────────────────
# CANARY SETTINGS
# ─────────────────────────────────────────────────────────────

CANARY_MARKER = b"CANARY_SENTINEL_DO_NOT_TOUCH"

CANARY_FILENAMES = [
    "important_passwords.txt",
    "financial_report_2024.csv",
    "employee_data_backup.doc",
    "system_recovery_keys.txt",
    "confidential_contracts.pdf",
]

CANARY_SUBDIRS = [
    "",
    "docs",
    "reports",
]

# ─────────────────────────────────────────────────────────────
# DETECTION SETTINGS
# ─────────────────────────────────────────────────────────────

KILL_TIMEOUT = 2
ALERT_SOUND = False

# ─────────────────────────────────────────────────────────────
# SAFETY
# ─────────────────────────────────────────────────────────────

SIMULATOR_TAG = "RANSOM_SIM_PROC"

DRY_RUN_ENV = "RANSOM_DRY_RUN"

# ─────────────────────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────────────────────

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"

LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ─────────────────────────────────────────────────────────────
# TERMINAL COLORS
# ─────────────────────────────────────────────────────────────

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
WHITE = "\033[97m"
BOLD = "\033[1m"
RESET = "\033[0m"

# ─────────────────────────────────────────────────────────────
# BANNER
# ─────────────────────────────────────────────────────────────

BANNER = f"""
{RED}
========================================================
        RANSOMWARE BEHAVIOUR SIMULATOR
========================================================
 Educational Use Only
 FoSC 23CSE313 Hackathon — Problem #24
========================================================
{RESET}
"""

# ─────────────────────────────────────────────────────────────
# ✅ COMPATIBILITY FIX (ADDED ONLY)
# ─────────────────────────────────────────────────────────────

DETECTOR_LOG = ACTIVITY_LOG

DETECTION_TIMEOUT_SECONDS = KILL_TIMEOUT