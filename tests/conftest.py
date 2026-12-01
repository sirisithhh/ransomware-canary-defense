"""Shared fixtures: every test runs against a throwaway sandbox, never real files."""

import pytest
from cryptography.fernet import Fernet

import detector.canary_generator as canary_generator
import recovery.recovery as recovery_module
import simulator.encryptor as encryptor_module


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """A temp sandbox with a few sample files, wired into every module."""
    box = tmp_path / "sandbox_test"
    (box / "docs").mkdir(parents=True)
    (box / "notes.txt").write_text("hello world")
    (box / "docs" / "plan.txt").write_text("phase one")
    (box / "data.csv").write_text("a,b\n1,2\n")

    logs = tmp_path / "logs"
    logs.mkdir()
    canaries = tmp_path / "canary_files"

    monkeypatch.setattr(encryptor_module, "SANDBOX_DIR", str(box))
    monkeypatch.setattr(recovery_module, "SANDBOX_DIR", str(box))
    monkeypatch.setattr(recovery_module, "LOG_DIR", str(logs))
    monkeypatch.setattr(canary_generator, "SANDBOX_DIR", str(box))
    monkeypatch.setattr(canary_generator, "CANARY_DIR", str(canaries))
    monkeypatch.setattr(
        canary_generator,
        "CANARY_MANIFEST_PATH",
        str(canaries / "canary_manifest.json"),
    )
    # Skip the artificial per-file delay so tests stay fast.
    monkeypatch.setattr(encryptor_module.time, "sleep", lambda _s: None)
    return box


@pytest.fixture
def key_path(tmp_path):
    path = tmp_path / "config" / "secret.key"
    path.parent.mkdir()
    path.write_bytes(Fernet.generate_key())
    return str(path)
