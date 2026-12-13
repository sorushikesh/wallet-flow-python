"""App errors. core/error_handlers.py turns them into JSON responses: ValidationError -> 422, NotFoundError -> 404."""


class ValidationError(Exception):
    def __init__(self, message: str, details: list[str] | None = None):
        super().__init__(message)
        self.details = details or []


class InsufficientFundsError(ValidationError):
    pass


class NotFoundError(Exception):
    pass
