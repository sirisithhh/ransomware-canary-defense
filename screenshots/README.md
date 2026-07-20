# 🛡️ Ransomware Behaviour Simulator & Canary File Detection

> **⚠️ EDUCATIONAL USE ONLY — FoSC 23CSE313 Cybersecurity Hackathon — Problem #24**
> This project simulates ransomware behaviour in an isolated folder for defensive research only.
> It is NOT malware. It does NOT spread. It does NOT persist. It is fully reversible.

---

## 📋 Table of Contents

1. [Project Overview](#-project-overview)
2. [Architecture](#-architecture)
3. [Features](#-features)
4. [Installation](#-installation)
5. [Usage](#-usage)
6. [Docker Setup](#-docker-setup)
7. [Testing Guide](#-testing-guide)
8. [MITRE ATT&CK Mapping](#-mitre-attck-mapping)
9. [Team Credits](#-team-credits)
10. [Safety Disclaimer](#-safety-disclaimer)

---

## 🎯 Project Overview

**Problem:** Ransomware is detected too late — after encryption has already begun.

**Solution:** A canary-file-based early warning system that:
- Simulates ransomware behaviour (AES encryption, file enumeration) inside a sandboxed test folder
- Places hidden canary files in strategic locations
- Detects any file access event on canary files within **< 2 seconds**
- Immediately kills the simulated ransomware process
- Preserves unencrypted files and generates an incident report
- Recovers all encrypted files using the stored AES key

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    sandbox_test/                          │
│  ┌──────────────┐   ┌──────────────┐   ┌─────────────┐  │
│  │  documents/  │   │  finance/    │   │    hr/      │  │
│  │  [canary ✦]  │   │  [canary ✦]  │   │  [canary ✦] │  │
│  └──────────────┘   └──────────────┘   └─────────────┘  │
└────────────────────────────┬─────────────────────────────┘
                             │ fs events
                    ┌────────▼────────┐
                    │  watchdog        │  (ReadDirectoryChangesW /
                    │  CanaryMonitor   │   inotify)
                    └────────┬────────┘
                             │ canary touched!
                    ┌────────▼────────┐
                    │  AlertSystem     │  → terminal alert + beep
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │ ProcessKiller    │  → psutil.terminate()
                    │ (psutil)         │  → verify dead
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │ IncidentReport   │  → logs/incident_report.json
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │ RecoveryEngine   │  → Fernet.decrypt() all .locked
                    └─────────────────┘
```

### MITRE ATT&CK Flow

```
[Discovery]          [Impact]              [Detection]
T1083 File &  ──►  T1486 Data       ──►  Canary Hit
Directory           Encrypted for         │
Discovery           Impact                ▼
(file enumeration)  (AES encrypt)    Process Kill
                                     + Incident Log
```

---

## ✅ Features

| Feature | Details |
|---|---|
| AES-128 Encryption | Fernet (AES-CBC + HMAC-SHA256) |
| Canary Files | 4 strategic locations in sandbox |
| Detection Speed | < 2 seconds from canary access |
| Cross-platform | Windows (ReadDirectoryChangesW) + Linux (inotify) |
| Process Kill | psutil SIGTERM → SIGKILL with verification |
| Full Recovery | Fernet decrypt + SHA-256 integrity verify |
| Incident Report | JSON with timestamp, PID, latency, file counts |
| Docker Isolation | Non-root user, no privileges, internal network |
| Logging | Separate logs per module + unified demo.log |
| Dry-run Mode | `--dry-run` flag for safe testing |

---

## 🚀 Installation

### Prerequisites

- Python 3.11+
- pip
- (Optional) Docker Desktop

### Step 1 — Install Python

```
https://www.python.org/downloads/
```
Tick **"Add Python to PATH"** during installation.

Verify:
```bash
python --version
```

### Step 2 — Clone / Download the Project

```bash
git clone https://github.com/your-team/ransomware-sim
cd ransomware-sim
```

### Step 3 — Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### Step 4 — Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 🖥️ Usage

### Option A — Full Automated Demo (Recommended)

```bash
python run_demo.py
```

This runs all phases automatically in one terminal.

### Option B — Manual (Two Terminals)

**Terminal 1 — Start the detector FIRST:**
```bash
python generate_samples.py        # Create dummy files
python detector/detector.py       # Start monitoring
```

**Terminal 2 — Run the simulator:**
```bash
python simulator/simulator.py     # Type YES to confirm
```

Watch Terminal 1 for the alert!

### Option C — Recovery Only

```bash
python recovery/recovery.py
```

### Dry Run (No disk writes)

```bash
python simulator/simulator.py --dry-run
```

---

## 🐳 Docker Setup

### Build

```bash
docker build -t ransim:latest -f docker/Dockerfile .
```

### Run

```bash
docker run --rm -it ransim:latest
```

### Docker Compose

```bash
docker-compose up --build     # Full demo
docker-compose down           # Cleanup
```

---

## 🧪 Testing Guide

### Test 1 — Normal Encryption

```bash
python generate_samples.py
python simulator/simulator.py --no-confirm
ls sandbox_test/**/*.locked   # Should see .locked files
```

### Test 2 — Canary Detection

```bash
python run_demo.py            # Watch for "CANARY HIT" alert
```

### Test 3 — Recovery

```bash
python recovery/recovery.py
ls sandbox_test/              # .locked files should be gone
```

### Test 4 — Dry Run (Safe)

```bash
python simulator/simulator.py --dry-run --no-confirm
# No files should be modified
```

### Test 5 — Latency Measurement

Check `logs/incident_report.json` after a demo run:

```json
{
  "detection_latency_ms": 412.5,
  ...
}
```

---

## 🗺️ MITRE ATT&CK Mapping

| Technique | ID | Our Simulation |
|---|---|---|
| File and Directory Discovery | T1083 | `file_enumerator.py` walks sandbox_test/ |
| Data Encrypted for Impact | T1486 | `encryptor.py` encrypts with Fernet AES |
| Inhibit System Recovery | T1490 | Simulated only — we keep the key |

**Detection Coverage:**
- T1083: Canary files alert on directory enumeration
- T1486: Canary modification triggers immediate kill

---

## 👥 Team Credits

| Person | Responsibility |
|---|---|
| Person 1 | File enumeration (`file_enumerator.py`) + AES encryption (`encryptor.py`) |
| Person 2 | Sample file generation (`generate_samples.py`) + Recovery (`recovery.py`) |
| Person 3 | Canary placement (`canary_generator.py`) + Monitor daemon (`monitor.py`) |
| Person 4 | Process killer (`process_killer.py`) + Alert system (`alert_system.py`) |
| Person 5 | Documentation, README, demo script, presentation, testing |

---

## ⚠️ Safety Disclaimer

```
THIS PROJECT IS FOR EDUCATIONAL USE ONLY.

- It ONLY operates inside the sandbox_test/ directory.
- It does NOT create persistence.
- It does NOT spread across networks.
- It does NOT evade antivirus.
- It does NOT touch system files.
- All encryption is fully reversible using the stored key.
- It is designed to TEACH DEFENSIVE CYBERSECURITY.

Do NOT modify this code to create real malware.
Doing so is illegal and unethical.
```

---

## 📁 Project Structure

```
ransomware_sim/
├── config/
│   ├── __init__.py
│   └── constants.py          # All project-wide settings
├── simulator/
│   ├── __init__.py
│   ├── file_enumerator.py    # Safe file discovery (Person 1)
│   ├── encryptor.py          # AES encryption module (Person 1)
│   └── simulator.py          # Simulation orchestrator
├── detector/
│   ├── __init__.py
│   ├── canary_generator.py   # Canary placement (Person 3)
│   ├── monitor.py            # Watchdog daemon (Person 3)
│   ├── process_killer.py     # psutil kill logic (Person 4)
│   ├── alert_system.py       # Alerts + incident report (Person 4)
│   └── detector.py           # Detector orchestrator
├── recovery/
│   ├── __init__.py
│   └── recovery.py           # Decryption + restore (Person 2)
├── sandbox_test/             # ALL simulation confined here
├── canary_files/             # Canary manifest storage
├── logs/                     # All log files
├── docker/
│   └── Dockerfile
├── docs/                     # Architecture docs
├── generate_samples.py       # Dummy file generator (Person 2)
├── run_demo.py               # Automated demo runner (Person 5)
├── requirements.txt
├── docker-compose.yml
└── README.md
```
