"""
=============================================================
  EDUCATIONAL USE ONLY
  generate_samples.py — Creates dummy files inside sandbox_test/
  These files are the ONLY targets for the simulator.
=============================================================
"""

import os
import sys

# ── Make sure the project root is on sys.path ──────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from config.constants import SANDBOX_DIR, GREEN, RESET, YELLOW, BOLD

# ── Sub-directories to create inside sandbox_test/ ─────────────────────────
SUBDIRS = ["docs", "reports", "images", "data"]

# ── Sample files: (relative-path, content) ─────────────────────────────────
SAMPLE_FILES: list[tuple[str, str]] = [
    ("readme.txt",                 "This is a sample readme file.\nFor testing purposes only.\n"),
    ("notes.txt",                  "Meeting notes:\n- Discuss Q4 budget\n- Review team KPIs\n"),
    ("todo.txt",                   "TODO:\n1. Finish report\n2. Send emails\n3. Update docs\n"),
    ("docs/project_plan.txt",      "Project Plan v1.0\nPhase 1: Research\nPhase 2: Development\n"),
    ("docs/requirements.txt",      "Functional Requirements:\nREQ-001: User login\nREQ-002: Dashboard\n"),
    ("reports/quarterly.csv",      "Month,Revenue,Expenses\nJan,50000,30000\nFeb,60000,32000\n"),
    ("reports/summary.csv",        "Department,Headcount\nEngineering,20\nMarketing,10\n"),
    ("data/config.json",           '{"app": "demo", "version": "1.0", "debug": false}\n'),
    ("data/users.csv",             "id,name,email\n1,Alice,alice@demo.com\n2,Bob,bob@demo.com\n"),
    ("images/photo_meta.txt",      "Image: vacation.jpg\nDate: 2024-07-15\nLocation: Beach\n"),
    ("images/gallery_index.txt",   "gallery/\n  vacation/\n  family/\n  work/\n"),
    ("draft_email.txt",            "Hi Team,\nPlease review the attached report.\nThanks,\nAdmin\n"),
    ("budget_2024.txt",            "Annual Budget 2024\nTotal: $500,000\nAllocated: $450,000\n"),
    ("employee_list.txt",          "Name,Role\nAlice,Developer\nBob,Designer\nCarol,Manager\n"),
    ("meeting_notes.txt",          "Attendees: Alice, Bob, Carol\nAgenda: Sprint Review\n"),
]


def generate_samples(verbose: bool = True) -> int:
    """
    Create all sub-directories and dummy files inside sandbox_test/.
    Returns the number of files written.
    """
    # ── Ensure base sandbox exists ─────────────────────────────────────────
    os.makedirs(SANDBOX_DIR, exist_ok=True)

    # ── Create sub-directories ─────────────────────────────────────────────
    for sub in SUBDIRS:
        path = os.path.join(SANDBOX_DIR, sub)
        os.makedirs(path, exist_ok=True)

    # ── Write each sample file ─────────────────────────────────────────────
    count = 0
    for rel_path, content in SAMPLE_FILES:
        full_path = os.path.join(SANDBOX_DIR, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)  # ensure parent exists

        # Never overwrite already-encrypted files
        if os.path.exists(full_path + ".locked"):
            if verbose:
                print(f"  {YELLOW}[SKIP]{RESET} {rel_path} (already encrypted)")
            continue

        with open(full_path, "w", encoding="utf-8") as fh:
            fh.write(content)

        count += 1
        if verbose:
            print(f"  {GREEN}[CREATED]{RESET} {rel_path}")

    return count


if __name__ == "__main__":
    print(f"\n{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  EDUCATIONAL USE ONLY — Dummy File Generator{RESET}")
    print(f"{BOLD}{'='*60}{RESET}\n")
    print(f"  Target directory: {SANDBOX_DIR}\n")

    n = generate_samples(verbose=True)

    print(f"\n  {GREEN}✓ {n} sample files created inside sandbox_test/{RESET}\n")