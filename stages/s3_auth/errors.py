from http import HTTPStatus

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from schemas import Problem


class ApiError(Exception):
    def __init__(self, status: int, code: str, detail: str, headers: dict | None = None):
        self.status, self.code, self.detail, self.headers = status, code, detail, headers


def problem(status: int, code: str, detail: str, headers=None, errors=None) -> JSONResponse:
    body = {"type": "about:blank", "title": HTTPStatus(status).phrase,
            "status": status, "code": code, "detail": detail}
    if errors:
        body["errors"] = errors
    return JSONResponse(body, status_code=status, headers=headers, media_type="application/problem+json")


def documented(*statuses: int) -> dict:
    """讓 /docs 顯示每個 endpoint 實際的錯誤格式。"""
    return {s: {"model": Problem} for s in statuses}


def install(app: FastAPI):
    @app.exception_handler(ApiError)
    def on_api_error(request, exc: ApiError):
        return problem(exc.status, exc.code, exc.detail, exc.headers)

    @app.exception_handler(RequestValidationError)
    def on_validation_error(request, exc: RequestValidationError):
        # 只回欄位和原因，不把使用者送來的原始值回傳出去
        errors = [{"field": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in exc.errors()]
        return problem(422, "validation_error", "輸入資料不符合規格", errors=errors)

    # 路徑打錯（404）、method 不對（405）也要是同一種格式
    @app.exception_handler(HTTPException)
    def on_http_error(request, exc: HTTPException):
        return problem(exc.status_code, "http_error", str(exc.detail), exc.headers)
