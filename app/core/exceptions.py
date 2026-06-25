from typing import Any


class AppException(Exception):
    def __init__(
        self,
        message: str,
        code: str,
        status_code: int = 400,
        details: Any = None,
    ) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details


class UnauthorizedException(AppException):
    def __init__(
        self,
        message: str = "Unauthorized.",
        code: str = "UNAUTHORIZED",
        details: Any = None,
    ) -> None:
        super().__init__(message=message, code=code, status_code=401, details=details)


class ForbiddenException(AppException):
    def __init__(
        self,
        message: str = "Forbidden.",
        code: str = "FORBIDDEN",
        details: Any = None,
    ) -> None:
        super().__init__(message=message, code=code, status_code=403, details=details)


class ConflictException(AppException):
    def __init__(
        self,
        message: str = "Conflict.",
        code: str = "CONFLICT",
        details: Any = None,
    ) -> None:
        super().__init__(message=message, code=code, status_code=409, details=details)


class NotFoundException(AppException):
    def __init__(
        self,
        message: str = "Resource not found.",
        code: str = "NOT_FOUND",
        details: Any = None,
    ) -> None:
        super().__init__(message=message, code=code, status_code=404, details=details)


class RateLimitException(AppException):
    def __init__(
        self,
        message: str = "Too many requests.",
        code: str = "RATE_LIMITED",
        details: Any = None,
    ) -> None:
        super().__init__(message=message, code=code, status_code=429, details=details)
