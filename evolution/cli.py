"""Command-line validation for versioned JSON contracts."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from evolution.codec import load_contract
from evolution.contracts import (
    EvalExample,
    EvaluationTrace,
    EvolutionRunManifest,
    SkillCandidate,
    SkillSnapshot,
)
from evolution.errors import EvolutionError


def _identifier(contract: object) -> str:
    if isinstance(contract, SkillSnapshot):
        return contract.name
    if isinstance(contract, EvalExample):
        return contract.example_id
    if isinstance(contract, EvaluationTrace):
        return contract.trace_id
    if isinstance(contract, SkillCandidate):
        return contract.candidate_id
    if isinstance(contract, EvolutionRunManifest):
        return contract.run_id
    raise TypeError(f"unsupported contract instance: {type(contract).__name__}")


def build_parser() -> argparse.ArgumentParser:
    """Build the standard-library CLI parser."""

    parser = argparse.ArgumentParser(
        prog="myhermes-evolve",
        description="Validate MyHermes self-evolution JSON contracts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser(
        "validate", help="decode and validate one JSON contract"
    )
    validate_parser.add_argument("json_path", type=Path, help="path to a contract JSON file")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Validate one contract and return a shell-friendly exit code."""

    args = build_parser().parse_args(argv)
    if args.command == "validate":
        try:
            contract = load_contract(args.json_path)
        except EvolutionError as exc:
            print("INVALID")
            print(f"error: {exc}")
            return 1
        print("OK")
        print(f"contract_type: {contract.contract_type}")
        print(f"schema_version: {contract.schema_version}")
        print(f"identifier: {_identifier(contract)}")
        return 0
    return 2
