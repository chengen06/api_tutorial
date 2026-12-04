from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import db

CURRENT_USER = "alice"


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init()
    yield


app = FastAPI(title="訂票系統 s1", lifespan=lifespan)


class BookingIn(BaseModel):
    event_id: int
    quantity: int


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
        raise HTTPException(404, "找不到活動")
    return dict(row)


@app.get("/v1/events")
def list_events(page: int = 1, size: int = 10):
    with db.connect() as conn:
        return paginate(conn, "events", "", (), page, size)


@app.get("/v1/events/{event_id}")
def get_event(event_id: int):
    with db.connect() as conn:
        return find_event(conn, event_id)


@app.post("/v1/bookings", status_code=201)
def create_booking(body: BookingIn):
    with db.connect() as conn:
        # 注意：先查再寫，併發時會超賣，階段 5 修正
        event = find_event(conn, body.event_id)
        if event["remaining"] < body.quantity:
            raise HTTPException(409, "剩餘票數不足")
        conn.execute("UPDATE events SET remaining = remaining - ? WHERE id = ?", (body.quantity, body.event_id))
        cur = conn.execute(
            "INSERT INTO bookings (user_id, event_id, quantity, status, created_at) VALUES (?, ?, ?, 'confirmed', ?)",
            (CURRENT_USER, body.event_id, body.quantity, datetime.now(timezone.utc).isoformat()),
        )
        return dict(conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone())


@app.get("/v1/me/bookings")
def my_bookings(page: int = 1, size: int = 10):
    with db.connect() as conn:
        return paginate(conn, "bookings", "WHERE user_id = ?", (CURRENT_USER,), page, size)


@app.post("/v1/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int):
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM bookings WHERE id = ? AND user_id = ?", (booking_id, CURRENT_USER)
        ).fetchone()
        if row is None:
            raise HTTPException(404, "找不到訂單")
        booking = dict(row)
        if booking["status"] == "confirmed":
            conn.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
            conn.execute(
                "UPDATE events SET remaining = remaining + ? WHERE id = ?",
                (booking["quantity"], booking["event_id"]),
            )
            booking["status"] = "cancelled"
        return booking
