import threading

from simulator.encryptor import AESEncryptor


def test_encrypt_file_replaces_plaintext_with_locked_copy(sandbox, key_path):
    target = sandbox / "notes.txt"
    result = AESEncryptor(key_path).encrypt_file(str(target), delay=0)

    assert result == str(target) + ".locked"
    assert not target.exists()
    assert (sandbox / "notes.txt.locked").exists()
    # Ciphertext must not leak the plaintext.
    assert b"hello world" not in (sandbox / "notes.txt.locked").read_bytes()


def test_dry_run_leaves_files_untouched(sandbox, key_path):
    target = sandbox / "notes.txt"
    AESEncryptor(key_path).encrypt_file(str(target), dry_run=True, delay=0)

    assert target.read_text() == "hello world"
    assert not (sandbox / "notes.txt.locked").exists()


def test_refuses_files_outside_sandbox(sandbox, key_path, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("precious")

    assert AESEncryptor(key_path).encrypt_file(str(outside), delay=0) is None
    assert outside.read_text() == "precious"


def test_refuses_sibling_directory_sharing_sandbox_prefix(sandbox, key_path, tmp_path):
    """Regression: a startswith() check would wrongly allow 'sandbox_test_evil'."""
    evil_dir = tmp_path / "sandbox_test_evil"
    evil_dir.mkdir()
    victim = evil_dir / "victim.txt"
    victim.write_text("precious")

    assert AESEncryptor(key_path).encrypt_file(str(victim), delay=0) is None
    assert victim.read_text() == "precious"


def test_does_not_double_encrypt(sandbox, key_path):
    locked = sandbox / "already.txt.locked"
    locked.write_bytes(b"x")

    assert AESEncryptor(key_path).encrypt_file(str(locked), delay=0) is None


def test_batch_stops_when_stop_event_is_set(sandbox, key_path):
    files = [str(sandbox / "notes.txt"), str(sandbox / "data.csv")]
    stop = threading.Event()
    stop.set()

    stats = AESEncryptor(key_path).encrypt_batch(files, stop_event=stop)

    assert stats["encrypted"] == 0
    assert (sandbox / "notes.txt").exists()


def test_key_is_generated_when_missing(sandbox, tmp_path):
    new_key = tmp_path / "fresh" / "secret.key"
    AESEncryptor(str(new_key))

    assert new_key.exists() and new_key.read_bytes().strip()
