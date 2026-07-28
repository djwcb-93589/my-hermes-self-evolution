"""版本化 JSON 合同的命令行校验。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from evolution.codec import load_contract
from evolution.contracts import (
    ConstraintReport,
    EvalDataset,
    EvalExample,
    EvaluationScore,
    EvaluationTrace,
    EvolutionReport,
    EvolutionRunManifest,
    SkillCandidate,
    SkillSnapshot,
)
from evolution.errors import EvolutionError


def _identifier(contract: object) -> str:
    if isinstance(contract, SkillSnapshot):
        return contract.skill_id
    if isinstance(contract, EvalExample):
        return contract.example_id
    if isinstance(contract, EvaluationTrace):
        return contract.target.target_id
    if isinstance(contract, SkillCandidate):
        return contract.candidate_id
    if isinstance(contract, EvolutionRunManifest):
        return contract.target.target_id
    if isinstance(contract, EvalDataset):
        return contract.dataset_id
    if isinstance(contract, EvaluationScore):
        return contract.score_id
    if isinstance(contract, ConstraintReport):
        return contract.report_id
    if isinstance(contract, EvolutionReport):
        return contract.report_id
    raise TypeError(f"unsupported contract instance: {type(contract).__name__}")


def build_parser() -> argparse.ArgumentParser:
    """构建标准库 CLI 参数解析器。"""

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
    """校验一个合同并返回适合 shell 使用的退出码。"""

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
        if isinstance(
            contract,
            (
                EvaluationTrace,
                EvolutionRunManifest,
                EvaluationScore,
                ConstraintReport,
            ),
        ):
            print(f"target_type: {contract.target.target_type}")
            print(f"target_id: {contract.target.target_id}")
        elif isinstance(contract, EvolutionReport):
            print(f"target_type: {contract.baseline_target.target_type}")
            print(f"target_id: {contract.baseline_target.target_id}")
        elif isinstance(contract, EvalDataset):
            print(f"target_type: {contract.target_type}")
            print(f"target_id: {contract.target_id}")
        print(f"identifier: {_identifier(contract)}")
        return 0
    return 2
