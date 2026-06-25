from typing import Any


def success_response(
    *,
    data: Any = None,
    message: str = "Request completed successfully.",
    code: str = "SUCCESS",
    details: Any = None,
) -> dict[str, Any]:
    return {
        "success": True,
        "message": message,
        "data": data,
        "status": {
            "success": True,
            "code": code,
            "details": details or {},
        },
    }


def error_response(
    *,
    message: str,
    code: str,
    details: Any = None,
) -> dict[str, Any]:
    return {
        "success": False,
        "message": message,
        "data": None,
        "status": {
            "success": False,
            "code": code,
            "details": details or {},
        },
    }
