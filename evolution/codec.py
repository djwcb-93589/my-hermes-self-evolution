"""合同的显式 JSON 编解码和原子持久化。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import cast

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
from evolution.contracts.common import ContractType, sha256_text
from evolution.errors import (
    ContractDecodeError,
    ContractTypeMismatchError,
    ContractWriteError,
    EvolutionError,
)

Contract = (
    SkillSnapshot
    | EvalExample
    | EvaluationTrace
    | SkillCandidate
    | EvolutionRunManifest
    | EvalDataset
    | EvaluationScore
    | ConstraintReport
    | EvolutionReport
)


def dump_contract(contract: Contract, path: str | Path) -> None:
    """使用同目录原子替换可靠写入已知合同。"""

    if not isinstance(
        contract,
        (
            SkillSnapshot,
            EvalExample,
            EvaluationTrace,
            SkillCandidate,
            EvolutionRunManifest,
            EvalDataset,
            EvaluationScore,
            ConstraintReport,
            EvolutionReport,
        ),
    ):
        raise ContractWriteError(
            f"contract: expected a known contract instance; actual {type(contract).__name__}"
        )
    destination = Path(path)
    if destination.exists() and destination.is_dir():
        raise ContractWriteError(
            f"destination: expected a file path; actual directory {str(destination)!r}"
        )

    try:
        data = contract.to_dict()
        serialized = json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"
    except EvolutionError:
        raise
    except (TypeError, ValueError) as exc:
        raise ContractWriteError(
            f"contract: expected JSON-serializable contract data; actual serialization error: {exc}"
        ) from exc

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(serialized)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, destination)
    except (OSError, UnicodeError) as exc:
        raise ContractWriteError(
            f"{str(destination)!r}: expected an atomically writable UTF-8 file; actual {exc}"
        ) from exc
    finally:
        if temporary_path is not None and temporary_path.exists():
            try:
                temporary_path.unlink()
            except OSError:
                # 主写入错误比清理错误更有诊断价值。
                pass


def _read_json_object(path: str | Path) -> dict[str, object]:
    source = Path(path)
    if source.is_dir():
        raise ContractDecodeError(
            f"{str(source)!r}: expected a JSON file; actual path is a directory"
        )
    try:
        text = source.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ContractDecodeError(
            f"{str(source)!r}: expected a readable UTF-8 JSON file; actual {exc}"
        ) from exc
    try:
        decoded = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ContractDecodeError(
            f"{str(source)!r}: expected valid JSON; actual decode error at line "
            f"{exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    if not isinstance(decoded, dict):
        raise ContractDecodeError(
            f"{str(source)!r}: expected a JSON object root; actual {type(decoded).__name__}"
        )
    return cast(dict[str, object], decoded)


def load_contract(path: str | Path) -> Contract:
    """先读取显式的 `contract_type`，再解码合同。"""

    data = _read_json_object(path)
    contract_type = data.get("contract_type")
    if not isinstance(contract_type, str):
        raise ContractTypeMismatchError(
            "contract.contract_type: expected one of the known contract type strings; "
            f"actual {type(contract_type).__name__} {contract_type!r}"
        )
    if contract_type == ContractType.SKILL_SNAPSHOT.value:
        return SkillSnapshot.from_dict(data)
    if contract_type == ContractType.EVAL_EXAMPLE.value:
        return EvalExample.from_dict(data)
    if contract_type == ContractType.EVALUATION_TRACE.value:
        return EvaluationTrace.from_dict(data)
    if contract_type == ContractType.SKILL_CANDIDATE.value:
        return SkillCandidate.from_dict(data)
    if contract_type == ContractType.EVOLUTION_RUN_MANIFEST.value:
        return EvolutionRunManifest.from_dict(data)
    if contract_type == ContractType.EVAL_DATASET.value:
        return EvalDataset.from_dict(data)
    if contract_type == ContractType.EVALUATION_SCORE.value:
        return EvaluationScore.from_dict(data)
    if contract_type == ContractType.CONSTRAINT_REPORT.value:
        return ConstraintReport.from_dict(data)
    if contract_type == ContractType.EVOLUTION_REPORT.value:
        return EvolutionReport.from_dict(data)
    raise ContractTypeMismatchError(
        "contract.contract_type: expected one of "
        f"{tuple(contract_type_value.value for contract_type_value in ContractType)!r}; "
        f"actual {contract_type!r}"
    )


def _load_expected(path: str | Path, expected_type: type[Contract]) -> Contract:
    contract = load_contract(path)
    if not isinstance(contract, expected_type):
        raise ContractTypeMismatchError(
            f"contract: expected {expected_type.__name__}; actual {type(contract).__name__}"
        )
    return contract


def load_skill_snapshot(path: str | Path) -> SkillSnapshot:
    """加载并校验 SkillSnapshot JSON 文档。"""

    return cast(SkillSnapshot, _load_expected(path, SkillSnapshot))


def load_eval_example(path: str | Path) -> EvalExample:
    """加载并校验 EvalExample JSON 文档。"""

    return cast(EvalExample, _load_expected(path, EvalExample))


def load_evaluation_trace(path: str | Path) -> EvaluationTrace:
    """加载并校验 EvaluationTrace JSON 文档。"""

    return cast(EvaluationTrace, _load_expected(path, EvaluationTrace))


def load_skill_candidate(path: str | Path) -> SkillCandidate:
    """加载并校验 SkillCandidate JSON 文档。"""

    return cast(SkillCandidate, _load_expected(path, SkillCandidate))


def load_evolution_run_manifest(path: str | Path) -> EvolutionRunManifest:
    """加载并校验 EvolutionRunManifest JSON 文档。"""

    return cast(EvolutionRunManifest, _load_expected(path, EvolutionRunManifest))


def load_eval_dataset(path: str | Path) -> EvalDataset:
    """加载并校验 EvalDataset JSON 文档。"""

    return cast(EvalDataset, _load_expected(path, EvalDataset))


def load_evaluation_score(path: str | Path) -> EvaluationScore:
    """加载并校验 EvaluationScore JSON 文档。"""

    return cast(EvaluationScore, _load_expected(path, EvaluationScore))


def load_constraint_report(path: str | Path) -> ConstraintReport:
    """加载并校验 ConstraintReport JSON 文档。"""

    return cast(ConstraintReport, _load_expected(path, ConstraintReport))


def load_evolution_report(path: str | Path) -> EvolutionReport:
    """加载并校验 EvolutionReport JSON 文档。"""

    return cast(EvolutionReport, _load_expected(path, EvolutionReport))
