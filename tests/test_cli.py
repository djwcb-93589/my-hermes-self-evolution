"""Subprocess tests for the contract validation CLI (evolution/cli.py)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys

import pytest

from conftest import EXAMPLES_DIR, OTHER_SHA256, make_skill_snapshot

EXAMPLE_FILES = [
    "skill_snapshot.json",
    "eval_example.json",
    "evaluation_trace.json",
    "skill_candidate.json",
    "evolution_run_manifest.json",
]

EXPECTED_IDENTIFIERS = {
    "skill_snapshot.json": "file-maintenance",
    "eval_example.json": "file-maintenance-basic-001",
    "evaluation_trace.json": "trace-file-maintenance-001",
    "skill_candidate.json": "candidate-file-maintenance-002",
    "evolution_run_manifest.json": "run-file-maintenance-001",
}


def _run_cli(path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "evolution", "validate", str(path)],
        capture_output=True,
        text=True,
    )


def _write(tmp_path, name: str, content: str) -> str:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return str(path)


def _assert_invalid(result: subprocess.CompletedProcess, *keywords: str) -> None:
    assert result.returncode != 0, result.stdout + result.stderr
    combined = result.stdout + result.stderr
    assert "INVALID" in combined
    assert "Traceback" not in result.stdout
    assert "Traceback" not in result.stderr
    for keyword in keywords:
        assert keyword in combined


# --------------------------------------------------------------------------- #
# Valid examples.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("name", EXAMPLE_FILES)
def test_cli_valid_example(name):
    result = _run_cli(EXAMPLES_DIR / name)
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout
    assert "contract_type:" in result.stdout
    assert "schema_version:" in result.stdout
    assert "identifier:" in result.stdout
    assert f"identifier: {EXPECTED_IDENTIFIERS[name]}" in result.stdout
    assert "Traceback" not in result.stdout
    assert "Traceback" not in result.stderr


# --------------------------------------------------------------------------- #
# Invalid examples.
# --------------------------------------------------------------------------- #

def test_cli_corrupted_json(tmp_path):
    path = _write(tmp_path, "broken.json", "{ not valid json")
    result = _run_cli(path)
    _assert_invalid(result, "JSON")


def test_cli_unsupported_schema_version(tmp_path):
    data = make_skill_snapshot().to_dict()
    data["schema_version"] = "1.1"
    path = _write(tmp_path, "snap.json", json.dumps(data))
    result = _run_cli(path)
    _assert_invalid(result, "schema_version")


def test_cli_hash_mismatch(tmp_path):
    data = make_skill_snapshot().to_dict()
    data["revision"] = OTHER_SHA256  # valid format, wrong content
    path = _write(tmp_path, "snap.json", json.dumps(data))
    result = _run_cli(path)
    _assert_invalid(result, "revision")


def test_cli_unknown_contract_type(tmp_path):
    path = _write(
        tmp_path,
        "unknown.json",
        json.dumps({"contract_type": "bogus", "schema_version": "1.0"}),
    )
    result = _run_cli(path)
    _assert_invalid(result, "contract_type")


def test_cli_missing_file(tmp_path):
    result = _run_cli(tmp_path / "does-not-exist.json")
    _assert_invalid(result)


# --------------------------------------------------------------------------- #
# Installed console-script entry point.
# --------------------------------------------------------------------------- #

def test_installed_console_script_entry_point():
    exe = shutil.which("myhermes-evolve")
    if exe is None:
        pytest.skip("myhermes-evolve console script is not on PATH")
    result = subprocess.run(
        [exe, "validate", str(EXAMPLES_DIR / "skill_snapshot.json")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout
    assert "contract_type:" in result.stdout
