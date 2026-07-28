"""基于文件系统的通用优化制品存储。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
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

    @staticmethod
    def _read_existing_or_conflict(
        path: Path,
        io_path: Path,
        content: bytes,
    ) -> None:
        """比较已存在制品并将相同内容视为幂等成功。"""

        try:
            existing = io_path.read_bytes()
        except OSError as exc:
            raise ContractWriteError(
                f"{str(path)!r}: unable to read existing artifact: {exc}"
            ) from exc
        if existing != content:
            raise ArtifactConflictError(
                f"{str(path)!r}: artifact exists with different content"
            )

    def _atomic_write_once(self, path: Path, content: bytes) -> None:
        """使用同目录临时文件和 hard-link 原子发布且不覆盖最终制品。"""

        io_path = self._io_path(path)
        io_path.parent.mkdir(parents=True, exist_ok=True)
        if io_path.exists():
            self._read_existing_or_conflict(path, io_path, content)
            return
        temporary_path: Path | None = None
        primary_error: Exception | None = None
        try:
            try:
                file_descriptor, temporary_name = tempfile.mkstemp(
                    prefix=".artifact-",
                    suffix=".tmp",
                    dir=str(io_path.parent),
                )
            except OSError as exc:
                raise ContractWriteError(
                    f"{str(path)!r}: unable to create a temporary artifact: {exc}"
                ) from exc
            temporary_path = Path(temporary_name)
            try:
                with os.fdopen(file_descriptor, "wb") as handle:
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
            except (OSError, ValueError) as exc:
                raise ContractWriteError(
                    f"{str(path)!r}: unable to fully write temporary artifact: {exc}"
                ) from exc
            try:
                os.link(self._io_path(temporary_path), io_path)
            except FileExistsError:
                self._read_existing_or_conflict(path, io_path, content)
            except OSError as exc:
                raise ContractWriteError(
                    f"{str(path)!r}: unable to atomically publish artifact: {exc}"
                ) from exc
        except Exception as exc:
            primary_error = exc
            raise
        finally:
            if temporary_path is not None:
                try:
                    self._io_path(temporary_path).unlink()
                except FileNotFoundError:
                    pass
                except OSError as cleanup_exc:
                    if primary_error is None:
                        raise ContractWriteError(
                            f"{str(path)!r}: unable to remove temporary artifact: {cleanup_exc}"
                        ) from cleanup_exc
                    primary_error.add_note(
                        f"unable to remove temporary artifact: {cleanup_exc}"
                    )

    def save_manifest(self, manifest: EvolutionRunManifest) -> None:
        """按 Manifest status 保存 running/completed/failed 等状态文件。"""

        content = _serialized_contract(manifest)
        path = self._run_root(manifest.run_id) / "manifests" / f"{manifest.status}.json"
        self._atomic_write_once(path, content)

    def save_target_contract(self, run_id: str, variant_id: str, contract: object) -> None:
        """使用目标合同类型和 Candidate 身份生成分层哈希路径。"""

        contract_type = getattr(contract, "contract_type", None)
        if not isinstance(contract_type, str) or not contract_type.strip():
            raise ContractWriteError("contract.contract_type: expected a non-empty string")
        candidate_id = getattr(contract, "candidate_id", None)
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise ContractWriteError(
                "contract.candidate_id: expected a non-blank candidate ID"
            )
        path = (
            self._variant_root(run_id, variant_id)
            / "target-contracts"
            / sha256_text(contract_type)
            / f"{sha256_text(candidate_id)}.json"
        )
        self._atomic_write_once(path, _serialized_contract(contract))

    def save_constraint_report(
        self, run_id: str, variant_id: str, report: ConstraintReport
    ) -> None:
        """保存约束报告并拒绝同名不同内容覆盖。"""

        path = self._variant_root(run_id, variant_id) / "constraints" / (
            f"{sha256_text(report.report_id)}.json"
        )
        self._atomic_write_once(path, _serialized_contract(report))

    def save_trace(
        self, run_id: str, variant_id: str, split: str, trace: EvaluationTrace
    ) -> None:
        """保存 split 下的 Trace。"""

        ensure_enum_value(split, DatasetSplit, "artifact_store", "split")
        if trace.run_id != run_id:
            raise ContractWriteError(
                f"trace {trace.trace_id!r}: expected run_id {run_id!r}; "
                f"actual {trace.run_id!r}"
            )
        path = self._variant_root(run_id, variant_id) / "traces" / split / (
            f"{sha256_text(trace.trace_id)}.json"
        )
        self._atomic_write_once(path, _serialized_contract(trace))

    def save_score(
        self, run_id: str, variant_id: str, split: str, score: EvaluationScore
    ) -> None:
        """保存 split 下的 Score。"""

        ensure_enum_value(split, DatasetSplit, "artifact_store", "split")
        if score.run_id != run_id:
            raise ContractWriteError(
                f"score {score.score_id!r}: expected run_id {run_id!r}; "
                f"actual {score.run_id!r}"
            )
        if score.split != split:
            raise ContractWriteError(
                f"score {score.score_id!r}: expected split {split!r}; "
                f"actual {score.split!r}"
            )
        path = self._variant_root(run_id, variant_id) / "scores" / split / (
            f"{sha256_text(score.score_id)}.json"
        )
        self._atomic_write_once(path, _serialized_contract(score))

    def save_evolution_report(self, report: EvolutionReport) -> None:
        """保存运行根目录中的 EvolutionReport。"""

        path = self._run_root(report.run_id) / "report.json"
        self._atomic_write_once(path, _serialized_contract(report))
