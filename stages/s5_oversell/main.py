import hashlib
import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import db
import errors
from auth import current_user
from errors import ApiError, documented
from schemas import BookingIn, BookingOut, BookingPage, EventOut, EventPage, Id, Page, Size


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init()
    yield


app = FastAPI(title="訂票系統 s5", lifespan=lifespan)
errors.install(app)
# 只放行教學用前端的來源；Authorization、Idempotency-Key 要列出來，preflight 才會過
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)


def paginate(conn, table: str, where: str, params: tuple, page: int, size: int) -> dict:
    # table 和 where 只能是程式裡的固定字串；使用者的值一律走 ? 參數
    total = conn.execute(f"SELECT COUNT(*) FROM {table} {where}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM {table} {where} ORDER BY id LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return {"items": [dict(r) for r in rows], "page": page, "size": size, "total": total}


def find_event(conn, event_id: int) -> dict:
    row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if row is None:
        raise ApiError(404, "event_not_found", "找不到活動")
    return dict(row)


@app.get("/v1/events", response_model=EventPage, responses=documented(422))
def list_events(page: Page = 1, size: Size = 10):
    with db.connect() as conn:
        return paginate(conn, "events", "", (), page, size)


@app.get("/v1/events/{event_id}", response_model=EventOut, responses=documented(404, 422))
def get_event(event_id: Id):
    with db.connect() as conn:
        return find_event(conn, event_id)


@app.post("/v1/bookings", status_code=201, response_model=BookingOut, responses=documented(400, 401, 404, 409, 422))
def create_booking(
    body: BookingIn,
    user: str = Depends(current_user),
    idempotency_key: Annotated[str | None, Header(max_length=200)] = None,
):
    # 宣告成選填再自己檢查，缺少時才能回 400（FastAPI 的必填欄位會回 422）
    if not idempotency_key:
        raise ApiError(400, "idempotency_key_required", "請帶 Idempotency-Key header")
    request_hash = hashlib.sha256(body.model_dump_json().encode()).hexdigest()

    # key、扣票、訂單在同一個 transaction：全部成功或全部不算
    with db.transaction() as conn:
        # 直接搶著寫入，用唯一鍵決定誰是第一個
        claimed = conn.execute(
            "INSERT INTO idempotency_keys (user_id, key, request_hash) VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
            (user, idempotency_key, request_hash),
        ).rowcount
        if not claimed:
            saved = conn.execute(
                "SELECT * FROM idempotency_keys WHERE user_id = ? AND key = ?", (user, idempotency_key)
            ).fetchone()
            if saved["request_hash"] != request_hash:
                raise ApiError(422, "idempotency_key_reused", "同一個 Idempotency-Key 不能用在不同內容")
            return JSONResponse(json.loads(saved["response_body"]), status_code=saved["status_code"])

        # 檢查和扣票是同一句 SQL，中間沒有別人可以插隊
        taken = conn.execute(
            "UPDATE events SET remaining = remaining - ? WHERE id = ? AND remaining >= ?",
            (body.quantity, body.event_id, body.quantity),
        ).rowcount
        if not taken:
            find_event(conn, body.event_id)  # 活動不存在回 404
            raise ApiError(409, "sold_out", "剩餘票數不足")
        cur = conn.execute(
            "INSERT INTO bookings (user_id, event_id, quantity, status, created_at) VALUES (?, ?, ?, 'confirmed', ?)",
            (user, body.event_id, body.quantity, datetime.now(timezone.utc).isoformat()),
        )
        booking = dict(conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone())
        conn.execute(
            "UPDATE idempotency_keys SET status_code = 201, response_body = ? WHERE user_id = ? AND key = ?",
            (json.dumps(booking), user, idempotency_key),
        )
    # 離開 with（COMMIT 成功）之後才回應
    return booking


@app.get("/v1/me/bookings", response_model=BookingPage, responses=documented(401, 422))
def my_bookings(page: Page = 1, size: Size = 10, user: str = Depends(current_user)):
    with db.connect() as conn:
        return paginate(conn, "bookings", "WHERE user_id = ?", (user,), page, size)


@app.post("/v1/bookings/{booking_id}/cancel", response_model=BookingOut, responses=documented(401, 404, 422))
def cancel_booking(booking_id: Id, user: str = Depends(current_user)):
    with db.transaction() as conn:
        # 只有「還是 confirmed」的那一次會改到資料，票才不會被加回兩次
        changed = conn.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ? AND user_id = ? AND status = 'confirmed'",
            (booking_id, user),
        ).rowcount
        row = conn.execute("SELECT * FROM bookings WHERE id = ? AND user_id = ?", (booking_id, user)).fetchone()
        if row is None:
            raise ApiError(404, "booking_not_found", "找不到訂單")
        if changed:
            conn.execute(
                "UPDATE events SET remaining = remaining + ? WHERE id = ?", (row["quantity"], row["event_id"])
            )
    return dict(row)
