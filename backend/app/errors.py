"""Ошибки API в формате application/problem+json (RFC 9457).

`code` — машинный код из OpenAPI (Problem.code), текст фронт берёт из copy/ru.json → errors.{code}.
Ошибки полей — `errors: [{field, code, params}]`, field — путь через точку.
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import state_machine as sm
from app.context import get_correlation_id

log = logging.getLogger("api")

PROBLEM_JSON = "application/problem+json"

TITLES = {
    400: "Некорректный запрос",
    401: "Нужно войти",
    403: "Нет доступа",
    404: "Не найдено",
    409: "Конфликт",
    413: "Файл слишком большой",
    422: "Проверьте данные",
    500: "Внутренняя ошибка",
    503: "Сервис временно недоступен",
}


def field_error(field: str, code: str, **params: Any) -> dict[str, Any]:
    error: dict[str, Any] = {"field": field, "code": code}
    if params:
        error["params"] = params
    return error


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        detail: str | None = None,
        *,
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(detail or code)
        self.status, self.code, self.detail, self.errors = status, code, detail, errors


def not_found(what: str = "Объект") -> ApiError:
    return ApiError(404, "NOT_FOUND", f"{what} не найден")


def validation(errors: list[dict[str, Any]], detail: str | None = None) -> ApiError:
    return ApiError(422, "VALIDATION_ERROR", detail, errors=errors)


def problem(status: int, code: str, detail: str | None = None, errors: list | None = None) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": TITLES.get(status, "Ошибка"),
        "status": status,
        "code": code,
        "correlation_id": get_correlation_id(),
    }
    if detail:
        body["detail"] = detail
    if errors:
        body["errors"] = errors
    return JSONResponse(body, status_code=status, media_type=PROBLEM_JSON)


# Типы ошибок pydantic → FieldErrorCode из OpenAPI.
PYDANTIC_CODES = {
    "missing": "REQUIRED",
    "string_too_long": "TOO_LONG",
}


def _pydantic_error(error: dict[str, Any]) -> dict[str, Any]:
    loc = [str(p) for p in error.get("loc", ()) if p not in ("body", "query", "path", "header")]
    code = PYDANTIC_CODES.get(error.get("type", ""), "INVALID_FORMAT")
    ctx = error.get("ctx") or {}
    params = {}
    if code == "TOO_LONG" and "max_length" in ctx:
        params["max"] = ctx["max_length"]
    for key in ("ge", "gt", "le", "lt"):
        if key in ctx:
            params["min" if key in ("ge", "gt") else "max"] = ctx[key]
    return field_error(".".join(loc) or "body", code, **params)


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
        return problem(exc.status, exc.code, exc.detail, exc.errors)

    @app.exception_handler(sm.VersionConflict)
    async def _version(_: Request, exc: sm.VersionConflict) -> JSONResponse:
        return problem(409, exc.code, str(exc))

    @app.exception_handler(sm.TransitionForbidden)
    async def _transition(_: Request, exc: sm.TransitionForbidden) -> JSONResponse:
        return problem(409, exc.code, str(exc))

    @app.exception_handler(sm.ActorNotAllowed)
    async def _actor(_: Request, exc: sm.ActorNotAllowed) -> JSONResponse:
        return problem(403, exc.code, str(exc))

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return problem(422, "VALIDATION_ERROR", errors=[_pydantic_error(e) for e in exc.errors()])

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        codes = {401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND", 413: "PAYLOAD_TOO_LARGE"}
        return problem(exc.status_code, codes.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error", exc_info=exc)
        return problem(500, "INTERNAL_ERROR")
