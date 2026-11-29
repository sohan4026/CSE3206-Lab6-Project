"""Domain errors raised by the service layer (no Flask code in here)."""


class ServiceError(Exception):
    """Base class for all business-rule errors."""


class ValidationError(ServiceError):
    """Input is invalid or a business rule is violated."""


class NotFoundError(ServiceError):
    """Requested record does not exist."""


class PermissionDeniedError(ServiceError):
    """User is not allowed to do this action."""
