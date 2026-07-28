"""不依赖模型的离线启发式评分器。"""

from __future__ import annotations

from typing import Protocol

from evolution.contracts import EvalExample, EvaluationScore, EvaluationTrace
from evolution.contracts.common import RunStatus
from evolution.errors import EvaluationScoringError


class FitnessEvaluator(Protocol):
    """将一个评估用例和已完成 Trace 转换为分数的边界。"""

    def score(
        self,
        *,
        example: EvalExample,
        trace: EvaluationTrace,
        dataset_id: str,
        dataset_version: str,
        split: str,
        score_id: str,
        scored_at: str,
    ) -> EvaluationScore:
        """返回一个可序列化的评估分数。"""
        ...


def _is_cjk(character: str) -> bool:
    """判断字符是否属于常见中日韩统一表意文字区间。"""

    codepoint = ord(character)
    return (
        0x3400 <= codepoint <= 0x4DBF
        or 0x4E00 <= codepoint <= 0x9FFF
        or 0xF900 <= codepoint <= 0xFAFF
    )


def _tokenize(text: str) -> tuple[str, ...]:
    """将英文、数字和中文转换为稳定的小写 token，并忽略标点空白。"""

    tokens: list[str] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            tokens.append("".join(current))
            current.clear()

    for character in text.casefold():
        if _is_cjk(character):
            flush()
            tokens.append(character)
        elif character.isalnum() or character == "_":
            current.append(character)
        else:
            flush()
    flush()
    return tuple(tokens)


class HeuristicFitnessEvaluator:
    """以预期行为关键词覆盖率计算可复现的代理分数。"""

    def __init__(
        self,
        evaluator_name: str = "heuristic_fitness",
        evaluator_version: str = "1.0",
    ) -> None:
        self.evaluator_name = evaluator_name
        self.evaluator_version = evaluator_version

    def score(
        self,
        *,
        example: EvalExample,
        trace: EvaluationTrace,
        dataset_id: str,
        dataset_version: str,
        split: str,
        score_id: str,
        scored_at: str,
    ) -> EvaluationScore:
        """按 token 覆盖率生成启发式 EvaluationScore。"""

        if not isinstance(example, EvalExample):
            raise EvaluationScoringError(
                f"example: expected EvalExample; actual {type(example).__name__}"
            )
        if not isinstance(trace, EvaluationTrace):
            raise EvaluationScoringError(
                f"trace: expected EvaluationTrace; actual {type(trace).__name__}"
            )
        if trace.example_id != example.example_id:
            raise EvaluationScoringError(
                f"trace.example_id: expected {example.example_id!r}; actual {trace.example_id!r}"
            )

        expected_tokens = _tokenize(example.expected_behavior)
        expected_set = set(expected_tokens)
        output_set = set(_tokenize(trace.final_output))
        matched = expected_set & output_set
        coverage = len(matched) / len(expected_set) if expected_set else 0.0
        missing = sorted(expected_set - output_set)
        failed = trace.status in {
            RunStatus.FAILED.value,
            RunStatus.CANCELLED.value,
        }
        if failed:
            coverage = 0.0
        overall_score = 0.0 if failed else round(0.3 + 0.7 * coverage, 6)
        final_output_empty = not bool(trace.final_output.strip())
        if failed:
            feedback = (
                f"Trace 状态为 {trace.status}，启发式分数固定为 0.0；"
                "本结果不判断语义正确性。"
            )
        elif coverage == 1.0:
            feedback = "基础关键词已全部覆盖；这是关键词代理结果，不代表语义正确性。"
        else:
            missing_text = "、".join(missing[:20])
            feedback = (
                f"缺少基础关键词：{missing_text}；"
                "这是关键词代理结果，不代表语义正确性。"
            )
        details: dict[str, object] = {
            "heuristic_only": True,
            "expected_token_count": len(expected_set),
            "output_token_count": len(output_set),
            "matched_token_count": 0 if failed else len(matched),
            "missing_tokens": [] if failed else missing[:20],
            "trace_status": trace.status,
            "error_present": trace.error is not None,
            "final_output_empty": final_output_empty,
        }
        return EvaluationScore(
            contract_type="evaluation_score",
            schema_version="2.0",
            score_id=score_id,
            run_id=trace.run_id,
            trace_id=trace.trace_id,
            example_id=example.example_id,
            target=trace.target,
            dataset_id=dataset_id,
            dataset_version=dataset_version,
            split=split,
            evaluator_name=self.evaluator_name,
            evaluator_version=self.evaluator_version,
            overall_score=overall_score,
            metrics={"expected_token_coverage": round(coverage, 6)},
            feedback=feedback,
            details=details,
            scored_at=scored_at,
        )
