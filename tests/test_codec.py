"""Tests for the JSON codec: round-trip, file format, errors, and atomic writes."""

from __future__ import annotations

import json
import os

import pytest

from conftest import (
    make_eval_example,
    make_evaluation_trace,
    make_run_manifest,
    make_skill_candidate,
    make_skill_snapshot,
)
from evolution.codec import (
    dump_contract,
    load_contract,
    load_eval_example,
    load_evaluation_trace,
    load_evolution_run_manifest,
    load_skill_candidate,
    load_skill_snapshot,
)
from evolution.contracts import SkillSnapshot
from evolution.errors import (
    ContractDecodeError,
    ContractTypeMismatchError,
    ContractWriteError,
)

CONTRACT_FACTORIES = [
    make_skill_snapshot,
    make_eval_example,
    make_evaluation_trace,
    make_skill_candidate,
    make_run_manifest,
]


# --------------------------------------------------------------------------- #
# Round-trip.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("factory", CONTRACT_FACTORIES)
def test_round_trip_write_read(factory, tmp_path):
    original = factory()
    path = tmp_path / "contract.json"
    dump_contract(original, path)
    loaded = load_contract(path)
    assert loaded.to_dict() == original.to_dict()


@pytest.mark.parametrize(
    "factory,loader",
    [
        (make_skill_snapshot, load_skill_snapshot),
        (make_eval_example, load_eval_example),
        (make_evaluation_trace, load_evaluation_trace),
        (make_skill_candidate, load_skill_candidate),
        (make_run_manifest, load_evolution_run_manifest),
    ],
)
def test_typed_loader_round_trip(factory, loader, tmp_path):
    original = factory()
    path = tmp_path / "contract.json"
    dump_contract(original, path)
    loaded = loader(path)
    assert loaded.to_dict() == original.to_dict()


def test_typed_loader_wrong_type_rejected(tmp_path):
    path = tmp_path / "snapshot.json"
    dump_contract(make_skill_snapshot(), path)
    for loader in (
        load_eval_example,
        load_evaluation_trace,
        load_skill_candidate,
        load_evolution_run_manifest,
    ):
        with pytest.raises(ContractTypeMismatchError):
            loader(path)


# --------------------------------------------------------------------------- #
# File format.
# --------------------------------------------------------------------------- #

def test_file_format_utf8_no_ascii_escape_indented_trailing_newline(tmp_path):
    snap = make_skill_snapshot(description="维护文档")
    path = tmp_path / "snapshot.json"
    dump_contract(snap, path)

    raw_bytes = path.read_bytes()
    # UTF-8 decodes cleanly.
    text = raw_bytes.decode("utf-8")
    # Trailing newline.
    assert text.endswith("\n")
    # 2-space indentation (first key begins on the next line indented by 2).
    assert text.startswith('{\n  "')
    # ensure_ascii=False: the non-ASCII characters are written literally.
    assert "维护文档" in text
    # Root node is a JSON object.
    assert isinstance(json.loads(text), dict)


# --------------------------------------------------------------------------- #
# Decode error scenarios.
# --------------------------------------------------------------------------- #

def test_corrupted_json_rejected(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{ not valid json", encoding="utf-8")
    with pytest.raises(ContractDecodeError):
        load_contract(path)


def test_root_list_rejected(tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ContractDecodeError):
        load_contract(path)


def test_root_string_rejected(tmp_path):
    path = tmp_path / "string.json"
    path.write_text('"just a string"', encoding="utf-8")
    with pytest.raises(ContractDecodeError):
        load_contract(path)


def test_missing_file_rejected(tmp_path):
    with pytest.raises(ContractDecodeError):
        load_contract(tmp_path / "does-not-exist.json")


def test_directory_rejected(tmp_path):
    with pytest.raises(ContractDecodeError):
        load_contract(tmp_path)


def test_unknown_contract_type_rejected(tmp_path):
    path = tmp_path / "unknown.json"
    path.write_text('{"contract_type": "bogus", "schema_version": "1.0"}', encoding="utf-8")
    with pytest.raises(ContractTypeMismatchError):
        load_contract(path)


def test_missing_contract_type_rejected(tmp_path):
    path = tmp_path / "notype.json"
    path.write_text('{"schema_version": "1.0"}', encoding="utf-8")
    with pytest.raises(ContractTypeMismatchError):
        load_contract(path)


def test_non_string_contract_type_rejected(tmp_path):
    path = tmp_path / "badtype.json"
    path.write_text('{"contract_type": 123, "schema_version": "1.0"}', encoding="utf-8")
    with pytest.raises(ContractTypeMismatchError):
        load_contract(path)


# --------------------------------------------------------------------------- #
# Dump error scenarios.
# --------------------------------------------------------------------------- #

def test_dump_unknown_object_rejected(tmp_path):
    with pytest.raises(ContractWriteError):
        dump_contract(object(), tmp_path / "x.json")


def test_dump_to_directory_rejected(tmp_path):
    with pytest.raises(ContractWriteError):
        dump_contract(make_skill_snapshot(), tmp_path)


def test_dump_to_missing_parent_directory_rejected(tmp_path):
    """The temp file is created in destination.parent; a missing parent dir
    makes NamedTemporaryFile raise, which the codec wraps as ContractWriteError."""
    target = tmp_path / "missing-dir" / "contract.json"
    with pytest.raises(ContractWriteError):
        dump_contract(make_skill_snapshot(), target)


# --------------------------------------------------------------------------- #
# Atomic write.
# --------------------------------------------------------------------------- #

def test_dump_replaces_existing_file(tmp_path):
    path = tmp_path / "contract.json"
    path.write_text("ORIGINAL CONTENT", encoding="utf-8")
    dump_contract(make_skill_snapshot(), path)
    loaded = load_contract(path)
    assert isinstance(loaded, SkillSnapshot)
    assert "ORIGINAL CONTENT" not in path.read_text(encoding="utf-8")


def test_no_tmp_leftover_after_successful_write(tmp_path):
    path = tmp_path / "contract.json"
    dump_contract(make_skill_snapshot(), path)
    leftovers = [p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []


def test_os_replace_failure_keeps_old_file(tmp_path, monkeypatch):
    path = tmp_path / "contract.json"
    path.write_text("ORIGINAL", encoding="utf-8")

    def boom(*args, **kwargs):
        raise OSError("simulated os.replace failure")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(ContractWriteError):
        dump_contract(make_skill_snapshot(), path)

    # Old content is preserved and no temp file remains.
    assert path.read_text(encoding="utf-8") == "ORIGINAL"
    leftovers = [p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []


def test_fsync_failure_cleans_temp_file(tmp_path, monkeypatch):
    path = tmp_path / "contract.json"

    def boom(fd):
        raise OSError("simulated fsync failure")

    monkeypatch.setattr(os, "fsync", boom)
    with pytest.raises(ContractWriteError):
        dump_contract(make_skill_snapshot(), path)

    # Destination was never created and no temp file remains.
    assert not path.exists()
    leftovers = [p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []
