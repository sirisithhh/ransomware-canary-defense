import os

import pytest

from simulator.file_enumerator import FileEnumerator


def names(paths):
    return {os.path.relpath(p).replace("\\", "/").split("/")[-1] for p in paths}


def test_finds_files_recursively(sandbox):
    targets = FileEnumerator(str(sandbox)).enumerate_target_files()

    assert names(targets) == {"notes.txt", "plan.txt", "data.csv"}


def test_skips_locked_key_log_and_hidden_files(sandbox):
    for skipped in ("old.txt.locked", "secret.key", "run.log", ".hidden"):
        (sandbox / skipped).write_text("x")

    targets = names(FileEnumerator(str(sandbox)).enumerate_target_files())

    assert targets == {"notes.txt", "plan.txt", "data.csv"}


def test_missing_sandbox_raises_helpful_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="generate_samples"):
        FileEnumerator(str(tmp_path / "nope"))


def test_count_remaining_separates_plain_and_encrypted(sandbox):
    (sandbox / "gone.txt.locked").write_text("x")

    counts = FileEnumerator(str(sandbox)).count_remaining()

    assert counts == {"plain": 3, "encrypted": 1}
