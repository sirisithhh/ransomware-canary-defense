import os

from detector.canary_generator import (
    load_canary_manifest,
    place_canary_files,
    verify_canary_integrity,
)


def test_places_canaries_and_returns_hash_manifest(sandbox):
    manifest = place_canary_files()

    assert manifest, "expected at least one canary"
    for path, digest in manifest.items():
        assert os.path.isfile(path)
        assert len(digest) == 64  # sha256 hex


def test_canaries_stay_inside_the_sandbox(sandbox):
    for path in place_canary_files():
        assert os.path.commonpath([path, str(sandbox)]) == str(sandbox)


def test_manifest_round_trips_through_disk(sandbox):
    placed = place_canary_files()

    assert load_canary_manifest() == placed


def test_integrity_check_detects_modification_and_deletion(sandbox):
    manifest = place_canary_files()
    path, digest = next(iter(manifest.items()))

    assert verify_canary_integrity(path, digest) is True

    with open(path, "a") as fh:
        fh.write("tampered")
    assert verify_canary_integrity(path, digest) is False

    os.remove(path)
    assert verify_canary_integrity(path, digest) is False
