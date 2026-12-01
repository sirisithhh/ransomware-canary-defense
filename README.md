<div align="center">

# 🛡️ Ransomware Canary Defense

### Catch ransomware **while it's still encrypting** — not after it's done.

A ransomware behaviour simulator paired with a canary-file detector that spots an attack in under a second,
kills the process, and restores every encrypted file.

<br>

[![CI](https://img.shields.io/github/actions/workflow/status/sirisithhh/ransomware-canary-defense/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/sirisithhh/ransomware-canary-defense/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Platform](https://img.shields.io/badge/Windows%20%7C%20Linux-supported-444?style=for-the-badge)
![MITRE](https://img.shields.io/badge/MITRE%20ATT%26CK-T1083%20%C2%B7%20T1486-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Use-Educational%20Only-yellow?style=for-the-badge)

[Quick Start](#-quick-start) · [How It Works](#-how-it-works) · [Results](#-results) · [Docker](#-docker) · [Safety](#%EF%B8%8F-safety-first)

</div>

---

> [!WARNING]
> **Educational use only.** Built to teach defensive cybersecurity.
> This is **not** malware: it only touches a sandbox folder, never spreads, never persists, and every change is reversible.

## 💡 Why this exists

Most defences notice ransomware **after** files are already gone. But ransomware has a tell: it
blindly touches *everything*, including files no human would ever open.

This project exploits that. It plants **decoy canary files** (`important_passwords.txt`,
`financial_report_2024.csv`, …) and watches them. The instant one is touched, the attack is
confirmed, stopped, logged and rolled back.

## ✨ Highlights

| | |
|---|---|
| ⚡ **Sub-second detection** | Canary hit → alert → kill, measured in milliseconds |
| 🔐 **Realistic simulation** | File enumeration + Fernet (AES-128-CBC + HMAC-SHA256) encryption |
| 🪤 **Canary tripwires** | Decoys planted across the sandbox, tracked by a SHA-256 manifest |
| 🔪 **Verified kill** | `psutil` terminates the process and confirms it's dead |
| ♻️ **Full recovery** | Decrypts every `.locked` file with integrity verification |
| 📋 **Incident reports** | JSON report with PID, latency, MITRE technique, files saved vs. lost |
| 🧪 **Dry-run mode** | Simulate safely without writing to disk |
| 🖥️ **Cross-platform** | `ReadDirectoryChangesW` on Windows, `inotify` on Linux (via `watchdog`) |

## 📊 Results

A real incident report produced by this project (full samples in [`docs/examples/`](docs/examples)). Numbers vary per run; the bundled demo has measured roughly 500–850 ms:

```json
{
  "event_type": "DELETED",
  "canary_path": "sandbox_test/important_passwords.txt",
  "kill_result": { "method": "SIGTERM", "success": true, "elapsed_ms": 5.6 },
  "files_encrypted": 6,
  "files_saved": 12,
  "detection_latency_ms": 852.0,
  "verdict": "RANSOMWARE_DETECTED",
  "mitre_technique": "T1486 - Data Encrypted for Impact"
}
```

| Metric | Value |
|---|---|
| Detection latency | **852 ms** |
| Process kill time | **5.6 ms** |
| Files saved from encryption | **12 of 18** |
| Recovery | **15 / 15** files restored, 0 failed ([`recovery_report.json`](docs/examples/recovery_report.json)) |

## ⚙️ How It Works

```mermaid
flowchart LR
    A[🦠 Simulator<br/>encrypts files] -->|touches| B[(sandbox_test/<br/>+ canary files)]
    B -->|fs events| C[👁️ CanaryMonitor<br/>watchdog]
    C -->|canary hit| D[🚨 AlertSystem]
    D --> E[🔪 ProcessKiller<br/>psutil]
    E --> F[📋 Incident Report<br/>JSON]
    F --> G[♻️ RecoveryEngine<br/>decrypt .locked]
```

1. **Setup** — sample files and canary files are created in `sandbox_test/`.
2. **Defend** — the detector starts watching the sandbox for canary activity.
3. **Attack** — the simulator enumerates and encrypts files with a `.locked` extension.
4. **Detect & respond** — a canary is touched, the alert fires, the simulator process is killed and verified dead.
5. **Report** — an incident report records what happened and how fast.
6. **Recover** — the recovery tool decrypts everything back to its original form.

## 🚀 Quick Start

```bash
git clone https://github.com/sirisithhh/ransomware-canary-defense.git
cd ransomware-canary-defense

python -m venv venv
venv\Scripts\activate          # Windows   (Linux/macOS: source venv/bin/activate)

pip install -r requirements.txt
```

### One command

```bash
python run_demo.py
```

Runs the whole story in a single terminal: generate files → plant canaries → launch the attack →
detect and stop it → recover everything.

### Or run each side yourself

Open **two terminals** in the project root.

**Terminal 1 — the defender** (start this first):

```bash
python utils/generate_samples.py
python detector/detector.py
```

**Terminal 2 — the attacker:**

```bash
python simulator/simulator.py
```

Watch Terminal 1 light up with the canary alert. Then restore your files:

```bash
python recovery/recovery.py
```

<details>
<summary><b>🎛️ All command-line options</b></summary>

<br>

| Command | What it does |
|---|---|
| `python simulator/simulator.py` | Run the simulator (asks for confirmation) |
| `python simulator/simulator.py --no-confirm` | Skip the confirmation prompt |
| `python simulator/simulator.py --dry-run` | Simulate without writing to disk |
| `python recovery/recovery.py` | Decrypt all `.locked` files |
| `python recovery/recovery.py --verify-only` | Verify decryption works without writing files |

</details>

## 🐳 Docker

```bash
docker build -t ransim:latest -f docker/Dockerfile .
docker run --rm -it ransim:latest

# or with Compose
docker-compose up --build
docker-compose down
```

## 🧪 Testing

An automated suite covers the encryptor, file enumerator, canary placement, live filesystem
monitoring, and full encrypt → recover round trips. Every test runs in a throwaway temp
sandbox, so it never touches real files. CI runs it on Linux and Windows.

```bash
pip install -r requirements-dev.txt
pytest
```

Manual scenarios:

| # | Scenario | How | Expected |
|---|---|---|---|
| 1 | Encryption | `generate_samples.py` → `simulator.py --no-confirm` | Files gain `.locked` extension |
| 2 | Canary detection | Start detector, then run simulator | Alert fires, simulator killed |
| 3 | Recovery | `python recovery/recovery.py` | `.locked` files restored |
| 4 | Dry run | `simulator.py --dry-run --no-confirm` | No files modified |
| 5 | Latency | Open `logs/incident_report.json` | `detection_latency_ms` recorded |

## 🗺️ MITRE ATT&CK Mapping

| Technique | ID | Where |
|---|---|---|
| File and Directory Discovery | `T1083` | [`simulator/file_enumerator.py`](simulator/file_enumerator.py) |
| Data Encrypted for Impact | `T1486` | [`simulator/encryptor.py`](simulator/encryptor.py) |
| Inhibit System Recovery | `T1490` | Simulated only; the key is retained for recovery |

## 📁 Project Structure

```
ransomware-canary-defense/
├── run_demo.py                            One-command end-to-end demo
├── config/        constants.py            Project-wide settings
├── simulator/     file_enumerator.py      Safe sandbox-only discovery
│                  encryptor.py            Fernet AES encryption
│                  simulator.py            Simulation entry point
├── detector/      canary_generator.py     Canary placement + manifest
│                  monitor.py              watchdog canary monitor
│                  process_killer.py       Verified process termination
│                  alert_system.py         Alerts + incident reports
│                  detector.py             Detector entry point
├── recovery/      recovery.py             Decrypt + integrity verification
├── utils/         generate_samples.py     Dummy file generator
├── tests/                                 pytest suite (runs in a temp sandbox)
├── docs/examples/                         Sample incident + recovery reports
├── docker/                                Dockerfile
├── .github/workflows/ci.yml               CI: Linux + Windows, Python 3.11/3.12
│
│   Generated at runtime (git-ignored):
├── sandbox_test/                          ← all simulation is confined here
├── canary_files/                          Canary manifest
├── logs/                                  Logs + incident reports
└── config/secret.key                      Encryption key, created on first run
```

## 🛡️ Safety First

This project is designed to **teach defence**, so it is deliberately constrained:

- ✅ Operates **only** inside `sandbox_test/`
- ✅ No persistence, no network spread, no antivirus evasion
- ✅ Never touches system files
- ✅ All encryption is reversible with the stored key
- ❌ Do **not** modify this code to build real malware. That is illegal and unethical.

## 🔮 Roadmap

- [x] Single-terminal automated demo (`python run_demo.py`)
- [x] Automated test suite and CI
- [ ] Entropy-based detection alongside canary files
- [ ] Dashboard for live detection events
- [ ] Screenshots / demo GIF

---

<div align="center">

**If this helped you understand ransomware defence, consider giving it a ⭐**

</div>
