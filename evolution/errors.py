"""Structured errors raised by the self-evolution contracts and codec."""


class EvolutionError(Exception):
    """Base class for expected self-evolution errors."""


class ContractValidationError(EvolutionError):
    """A decoded or constructed contract does not satisfy its contract."""


class UnsupportedSchemaVersionError(ContractValidationError):
    """The contract uses an unsupported schema major version."""


class ContractTypeMismatchError(ContractValidationError):
    """A contract type is missing, unknown, or differs from the expected type."""


class MissingContractFieldError(ContractValidationError):
    """A required contract field is absent."""


class UnknownContractFieldError(ContractValidationError):
    """A contract contains a field that its schema does not define."""


class InvalidContractFieldError(ContractValidationError):
    """A contract field has an invalid type or value."""


class ContentHashMismatchError(ContractValidationError):
    """A content hash does not match the associated text."""


class ContractDecodeError(EvolutionError):
    """A file cannot be decoded as a JSON contract document."""


class ContractWriteError(EvolutionError):
    """A contract cannot be durably written to its destination."""
