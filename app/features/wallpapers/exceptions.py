from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException


class PartnershipNotFoundException(NotFoundException):
    def __init__(self) -> None:
        super().__init__(
            message="Active partnership was not found.",
            code="PARTNERSHIP_NOT_FOUND",
        )


class WallpaperNotFoundException(NotFoundException):
    def __init__(self) -> None:
        super().__init__(
            message="Wallpaper was not found.",
            code="WALLPAPER_NOT_FOUND",
        )


class UnauthorizedWallpaperAccessException(ForbiddenException):
    def __init__(self) -> None:
        super().__init__(
            message="You do not have access to this wallpaper.",
            code="UNAUTHORIZED_WALLPAPER_ACCESS",
        )


class InvalidOperationVersionException(ConflictException):
    def __init__(self) -> None:
        super().__init__(
            message="Wallpaper version is stale. Please sync before saving.",
            code="INVALID_OPERATION_VERSION",
        )
