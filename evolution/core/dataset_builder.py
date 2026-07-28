"""评估用例加载和确定性数据集构建。"""

from __future__ import annotations

from pathlib import Path
import random

from evolution.codec import load_contract, load_eval_example
from evolution.contracts import EvalDataset, EvalExample
from evolution.errors import DatasetBuildError


def build_eval_dataset(
    *,
    dataset_id: str,
    dataset_version: str,
    target_type: str,
    target_id: str,
    target_display_name: str,
    source: str,
    random_seed: int,
    examples: tuple[EvalExample, ...],
    created_at: str,
) -> EvalDataset:
    """复制并按固定种子将用例分为 train、val、holdout 三组。"""

    if not isinstance(examples, tuple):
        raise DatasetBuildError(
            f"examples: expected tuple[EvalExample, ...]; actual {type(examples).__name__}"
        )
    if len(examples) < 4:
        raise DatasetBuildError(
            f"examples: expected at least four examples; actual {len(examples)}"
        )
    for index, example in enumerate(examples):
        if not isinstance(example, EvalExample):
            raise DatasetBuildError(
                f"examples[{index}]: expected EvalExample; actual "
                f"{type(example).__name__} {example!r}"
            )
    example_ids = [example.example_id for example in examples]
    if len(set(example_ids)) != len(example_ids):
        raise DatasetBuildError("examples: expected globally unique example_id values")
    if any(example.source != source for example in examples):
        raise DatasetBuildError(
            f"examples: expected every source to equal {source!r}; actual mixed sources"
        )

    shuffled = list(examples)
    random.Random(random_seed).shuffle(shuffled)
    train_count = len(shuffled) // 2
    remaining_count = len(shuffled) - train_count
    val_count = remaining_count // 2
    return EvalDataset(
        contract_type="eval_dataset",
        schema_version="2.0",
        dataset_id=dataset_id,
        dataset_version=dataset_version,
        target_type=target_type,
        target_id=target_id,
        target_display_name=target_display_name,
        source=source,
        random_seed=random_seed,
        train_examples=tuple(shuffled[:train_count]),
        val_examples=tuple(shuffled[train_count : train_count + val_count]),
        holdout_examples=tuple(shuffled[train_count + val_count :]),
        created_at=created_at,
    )


def load_golden_examples(paths: tuple[str | Path, ...]) -> tuple[EvalExample, ...]:
    """按调用方提供的显式文件列表加载 golden 用例。"""

    if not isinstance(paths, tuple) or not paths:
        raise DatasetBuildError(
            f"paths: expected a non-empty tuple of file paths; actual {paths!r}"
        )
    examples: list[EvalExample] = []
    seen_ids: set[str] = set()
    for path in paths:
        example = load_eval_example(path)
        if example.source != "golden":
            raise DatasetBuildError(
                f"{str(path)!r}: expected source 'golden'; actual {example.source!r}"
            )
        if example.example_id in seen_ids:
            raise DatasetBuildError(
                f"{str(path)!r}: expected a unique example_id; actual {example.example_id!r}"
            )
        seen_ids.add(example.example_id)
        examples.append(example)
    return tuple(examples)


def load_golden_examples_from_directory(directory: str | Path) -> tuple[EvalExample, ...]:
    """只加载指定目录第一层、按文件名排序的 golden JSON 用例。"""

    source = Path(directory)
    if not source.is_dir():
        raise DatasetBuildError(
            f"{str(source)!r}: expected an existing directory; actual path is not a directory"
        )
    paths = tuple(sorted(source.glob("*.json"), key=lambda path: path.name))
    example_paths = tuple(
        path
        for path in paths
        if isinstance(load_contract(path), EvalExample)
    )
    if not example_paths:
        raise DatasetBuildError(
            f"{str(source)!r}: expected at least one JSON golden example; actual none"
        )
    return load_golden_examples(example_paths)
