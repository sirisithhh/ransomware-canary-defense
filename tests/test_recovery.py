import pytest
from cryptography.fernet import Fernet

from recovery.recovery import RecoveryEngine
from simulator.encryptor import AESEncryptor


def _encrypt_everything(sandbox, key_path):
    enc = AESEncryptor(key_path)
    for path in list(sandbox.rglob("*.*")):
        enc.encrypt_file(str(path), delay=0)


def test_round_trip_restores_original_contents(sandbox, key_path):
    _encrypt_everything(sandbox, key_path)
    assert not (sandbox / "notes.txt").exists()

    stats = RecoveryEngine(key_path).recover_all(sandbox=str(sandbox))

    assert stats["recovered"] == 3 and stats["failed"] == 0
    assert (sandbox / "notes.txt").read_text() == "hello world"
    assert (sandbox / "docs" / "plan.txt").read_text() == "phase one"
    assert not list(sandbox.rglob("*.locked"))


def test_verify_only_does_not_modify_disk(sandbox, key_path):
    _encrypt_everything(sandbox, key_path)

    stats = RecoveryEngine(key_path).recover_all(sandbox=str(sandbox), verify_only=True)

    assert stats["recovered"] == 3
    assert (sandbox / "notes.txt.locked").exists()
    assert not (sandbox / "notes.txt").exists()


def test_wrong_key_fails_safely_and_keeps_ciphertext(sandbox, key_path, tmp_path):
    _encrypt_everything(sandbox, key_path)
    wrong = tmp_path / "wrong.key"
    wrong.write_bytes(Fernet.generate_key())

    stats = RecoveryEngine(str(wrong)).recover_all(sandbox=str(sandbox))

    assert stats["recovered"] == 0 and stats["failed"] == 3
    assert (sandbox / "notes.txt.locked").exists()


def test_missing_key_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="KEY NOT FOUND"):
        RecoveryEngine(str(tmp_path / "missing.key"))
