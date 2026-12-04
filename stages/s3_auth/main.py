import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI

import db
import errors
from auth import current_user
from errors import ApiError, documented
from schemas import BookingIn, BookingOut, BookingPage, EventOut, EventPage, Id, Page, Size


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init()
    yield


app = FastAPI(title="訂票系統 s3", lifespan=lifespan)
errors.install(app)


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


@app.post("/v1/bookings", status_code=201, response_model=BookingOut, responses=documented(401, 404, 409, 422))
def create_booking(body: BookingIn, user: str = Depends(current_user)):
    with db.connect() as conn:
        # 注意：先查再寫，併發時會超賣，階段 5 修正
        event = find_event(conn, body.event_id)
        if event["remaining"] < body.quantity:
            raise ApiError(409, "sold_out", "剩餘票數不足")
        # 教學用：放大「查」和「寫」之間的空檔，讓超賣容易重現（預設 0 秒）
        time.sleep(float(os.environ.get("RACE_DELAY", "0")))
        conn.execute("UPDATE events SET remaining = remaining - ? WHERE id = ?", (body.quantity, body.event_id))
        cur = conn.execute(
            "INSERT INTO bookings (user_id, event_id, quantity, status, created_at) VALUES (?, ?, ?, 'confirmed', ?)",
            (user, body.event_id, body.quantity, datetime.now(timezone.utc).isoformat()),
        )
        return dict(conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone())


@app.get("/v1/me/bookings", response_model=BookingPage, responses=documented(401, 422))
def my_bookings(page: Page = 1, size: Size = 10, user: str = Depends(current_user)):
    with db.connect() as conn:
        return paginate(conn, "bookings", "WHERE user_id = ?", (user,), page, size)


@app.post("/v1/bookings/{booking_id}/cancel", response_model=BookingOut, responses=documented(401, 404, 422))
def cancel_booking(booking_id: Id, user: str = Depends(current_user)):
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM bookings WHERE id = ? AND user_id = ?", (booking_id, user)
        ).fetchone()
        if row is None:
            raise ApiError(404, "booking_not_found", "找不到訂單")
        booking = dict(row)
        if booking["status"] == "confirmed":
            conn.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
            conn.execute(
                "UPDATE events SET remaining = remaining + ? WHERE id = ?",
                (booking["quantity"], booking["event_id"]),
            )
            booking["status"] = "cancelled"
        return booking
