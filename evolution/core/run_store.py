"""基于文件系统的通用优化制品存储。"""

from __future__ import annotations

from collections.abc import Mapping
import json
import os
from pathlib import Path
from typing import Protocol

from evolution.contracts import (
    ConstraintReport,
    EvaluationScore,
    EvaluationTrace,
    EvolutionReport,
    EvolutionRunManifest,
)
from evolution.contracts.common import DatasetSplit, ensure_enum_value, ensure_non_empty_string, sha256_text
from evolution.errors import ArtifactConflictError, ContractWriteError


class EvolutionArtifactStore(Protocol):
    """保存通用优化运行产物的目标无关接口。"""

    def save_manifest(self, manifest: EvolutionRunManifest) -> None:
        """保存状态专属 Manifest。"""
        ...

    def save_target_contract(self, run_id: str, variant_id: str, contract: object) -> None:
        """保存目标适配层产生的 Candidate 或其他目标合同。"""
        ...

    def save_constraint_report(
        self, run_id: str, variant_id: str, report: ConstraintReport
    ) -> None:
        """保存某个版本的约束报告。"""
        ...

    def save_trace(
        self, run_id: str, variant_id: str, split: str, trace: EvaluationTrace
    ) -> None:
        """保存指定 split 的 Trace。"""
        ...

    def save_score(
        self, run_id: str, variant_id: str, split: str, score: EvaluationScore
    ) -> None:
        """保存指定 split 的 Score。"""
        ...

    def save_evolution_report(self, report: EvolutionReport) -> None:
        """保存完整 EvolutionReport。"""
        ...


def _serialized_contract(contract: object) -> bytes:
    """将已知合同转换为稳定 UTF-8 JSON 字节。"""

    to_dict = getattr(contract, "to_dict", None)
    if not callable(to_dict):
        raise ContractWriteError(
            f"contract: expected a serializable contract; actual {type(contract).__name__}"
        )
    try:
        return (
            json.dumps(
                to_dict(),
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise ContractWriteError(f"contract: expected JSON-serializable data; actual {exc}") from exc


class FileSystemEvolutionArtifactStore:
    """在指定 root 下保存不可覆盖的、使用哈希路径的运行产物。"""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser().resolve()

    def _run_root(self, run_id: str) -> Path:
        ensure_non_empty_string(run_id, "artifact_store", "run_id")
        return self.root / "runs" / sha256_text(run_id)

    def _variant_root(self, run_id: str, variant_id: str) -> Path:
        ensure_non_empty_string(variant_id, "artifact_store", "variant_id")
        return self._run_root(run_id) / "variants" / sha256_text(variant_id)

    @staticmethod
    def _io_path(path: Path) -> Path:
        """在 Windows 上为深层哈希路径启用扩展路径语法。"""

        if os.name != "nt":
            return path
        absolute = str(path.absolute())
        if absolute.startswith("\\\\?\\"):
            return path
        if absolute.startswith("\\\\"):
            return Path("\\\\?\\UNC\\" + absolute[2:])
        return Path("\\\\?\\" + absolute)

    def _write_once(self, path: Path, content: bytes) -> None:
        io_path = self._io_path(path)
        io_path.parent.mkdir(parents=True, exist_ok=True)
        if io_path.exists():
            try:
                existing = io_path.read_bytes()
            except OSError as exc:
                raise ContractWriteError(f"{str(path)!r}: unable to read existing artifact: {exc}") from exc
            if existing == content:
                return
            raise ArtifactConflictError(
                f"{str(path)!r}: artifact exists with different content"
            )
        try:
            with io_path.open("xb") as handle:
                handle.write(content)
        except FileExistsError:
            try:
                existing = io_path.read_bytes()
            except OSError as exc:
                raise ContractWriteError(f"{str(path)!r}: unable to read raced artifact: {exc}") from exc
            if existing != content:
                raise ArtifactConflictError(
                    f"{str(path)!r}: artifact exists with different content"
                )
        except OSError as exc:
            raise ContractWriteError(f"{str(path)!r}: unable to write artifact: {exc}") from exc

    def save_manifest(self, manifest: EvolutionRunManifest) -> None:
        """按 Manifest status 保存 running/completed/failed 等状态文件。"""

        content = _serialized_contract(manifest)
        path = self._run_root(manifest.run_id) / "manifests" / f"{manifest.status}.json"
        self._write_once(path, content)

    def save_target_contract(self, run_id: str, variant_id: str, contract: object) -> None:
        """使用目标合同自身的类型和身份生成哈希文件名。"""

        contract_type = getattr(contract, "contract_type", None)
        if not isinstance(contract_type, str) or not contract_type.strip():
            raise ContractWriteError("contract.contract_type: expected a non-empty string")
        identifier = getattr(contract, "candidate_id", None)
        if identifier is None:
            identifier = getattr(contract, "skill_id", None)
        if not isinstance(identifier, str) or not identifier.strip():
            raise ContractWriteError("contract: expected candidate_id or skill_id")
        path = self._variant_root(run_id, variant_id) / "target-contracts" / (
            f"{sha256_text(identifier)}.json"
        )
        self._write_once(path, _serialized_contract(contract))

    def save_constraint_report(
        self, run_id: str, variant_id: str, report: ConstraintReport
    ) -> None:
        """保存约束报告并拒绝同名不同内容覆盖。"""

        path = self._variant_root(run_id, variant_id) / "constraints" / (
            f"{sha256_text(report.report_id)}.json"
        )
        self._write_once(path, _serialized_contract(report))

    def save_trace(
        self, run_id: str, variant_id: str, split: str, trace: EvaluationTrace
    ) -> None:
        """保存 split 下的 Trace。"""

        ensure_enum_value(split, DatasetSplit, "artifact_store", "split")
        path = self._variant_root(run_id, variant_id) / "traces" / split / (
            f"{sha256_text(trace.trace_id)}.json"
        )
        self._write_once(path, _serialized_contract(trace))

    def save_score(
        self, run_id: str, variant_id: str, split: str, score: EvaluationScore
    ) -> None:
        """保存 split 下的 Score。"""

        ensure_enum_value(split, DatasetSplit, "artifact_store", "split")
        path = self._variant_root(run_id, variant_id) / "scores" / split / (
            f"{sha256_text(score.score_id)}.json"
        )
        self._write_once(path, _serialized_contract(score))

    def save_evolution_report(self, report: EvolutionReport) -> None:
        """保存运行根目录中的 EvolutionReport。"""

        path = self._run_root(report.run_id) / "report.json"
        self._write_once(path, _serialized_contract(report))
