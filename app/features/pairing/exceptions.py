from app.core.exceptions import AppException, ConflictException, NotFoundException


class PairCodeRequiredException(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="Pair code is required.",
            code="PAIR_CODE_REQUIRED",
            status_code=400,
        )


class PairingCodeNotFoundException(NotFoundException):
    def __init__(self) -> None:
        super().__init__(
            message="Invalid pair code.",
            code="PAIRING_CODE_NOT_FOUND",
        )


class CannotJoinOwnCodeException(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="You cannot pair with yourself.",
            code="CANNOT_JOIN_OWN_CODE",
            status_code=400,
        )


class CurrentUserAlreadyPairedException(ConflictException):
    def __init__(self) -> None:
        super().__init__(
            message="You are already paired with someone.",
            code="USER_ALREADY_HAS_PARTNER",
        )


class TargetUserAlreadyPairedException(ConflictException):
    def __init__(self) -> None:
        super().__init__(
            message="This user is already paired with someone else.",
            code="TARGET_USER_ALREADY_HAS_PARTNER",
        )
