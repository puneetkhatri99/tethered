from app.core.exceptions import ConflictException, ForbiddenException, UnauthorizedException


class EmailAlreadyExistsException(ConflictException):
    def __init__(self) -> None:
        super().__init__(
            message="Email already exists.",
            code="EMAIL_ALREADY_EXISTS",
        )


class InvalidCredentialsException(UnauthorizedException):
    def __init__(self) -> None:
        super().__init__(
            message="Invalid email or password.",
            code="INVALID_CREDENTIALS",
        )


class InvalidOrExpiredTokenException(UnauthorizedException):
    def __init__(self) -> None:
        super().__init__(
            message="Invalid or expired token.",
            code="INVALID_OR_EXPIRED_TOKEN",
        )


class UserDisabledException(ForbiddenException):
    def __init__(self) -> None:
        super().__init__(
            message="User is disabled.",
            code="USER_DISABLED",
        )


class EmailNotVerifiedException(ForbiddenException):
    def __init__(self) -> None:
        super().__init__(
            message="Please verify your email before continuing.",
            code="EMAIL_NOT_VERIFIED",
        )
