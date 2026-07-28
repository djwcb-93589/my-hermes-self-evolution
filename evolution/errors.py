"""自进化合同和编解码器抛出的结构化错误。"""


class EvolutionError(Exception):
    """预期的自进化错误基类。"""


class ContractValidationError(EvolutionError):
    """解码或构造出的合同不满足合同约束。"""


class UnsupportedSchemaVersionError(ContractValidationError):
    """合同使用了不支持的 schema 主版本。"""


class ContractTypeMismatchError(ContractValidationError):
    """合同类型缺失、未知或与预期类型不一致。"""


class MissingContractFieldError(ContractValidationError):
    """合同缺少必填字段。"""


class UnknownContractFieldError(ContractValidationError):
    """合同包含 schema 未定义的字段。"""


class InvalidContractFieldError(ContractValidationError):
    """合同字段的类型或值无效。"""


class ContentHashMismatchError(ContractValidationError):
    """内容哈希与关联文本不一致。"""


class ContractDecodeError(EvolutionError):
    """文件无法解码为 JSON 合同文档。"""


class DatasetBuildError(EvolutionError):
    """数据集构建时的输入或切分错误。"""


class EvaluationScoringError(EvolutionError):
    """离线评估评分过程中的输入或计算错误。"""


class ConstraintValidationError(EvolutionError):
    """生成约束报告时的输入类型或策略参数错误。"""


class EvolutionPipelineError(EvolutionError):
    """通用优化编排过程中的一致性或业务流程错误。"""


class MutationContractError(EvolutionError):
    """MutationEngine 返回候选版本时的合同错误。"""


class ArtifactConflictError(EvolutionError):
    """文件制品已存在但内容不一致时的冲突错误。"""


class ContractWriteError(EvolutionError):
    """合同无法可靠写入目标位置。"""
