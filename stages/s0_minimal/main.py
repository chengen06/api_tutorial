from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="訂票系統 s0")

# 先寫死使用者，認證留到階段 3
CURRENT_USER = "alice"

events = {
    1: {"id": 1, "name": "Python 台北年會", "starts_at": "2027-03-20T09:00:00+08:00", "capacity": 100, "remaining": 100},
    2: {"id": 2, "name": "限量工作坊", "starts_at": "2027-04-10T14:00:00+08:00", "capacity": 1, "remaining": 1},
    3: {"id": 3, "name": "後端讀書會", "starts_at": "2027-05-05T19:00:00+08:00", "capacity": 30, "remaining": 30},
}
bookings: dict[int, dict] = {}


class BookingIn(BaseModel):
    event_id: int
    quantity: int


def paginate(items: list, page: int, size: int) -> dict:
    start = (page - 1) * size
    return {"items": items[start:start + size], "page": page, "size": size, "total": len(items)}


@app.get("/v1/events")
def list_events(page: int = 1, size: int = 10):
    return paginate(list(events.values()), page, size)


@app.get("/v1/events/{event_id}")
def get_event(event_id: int):
    if event_id not in events:
        raise HTTPException(404, "找不到活動")
    return events[event_id]


@app.post("/v1/bookings", status_code=201)
def create_booking(body: BookingIn):
    event = get_event(body.event_id)
    if event["remaining"] < body.quantity:
        raise HTTPException(409, "剩餘票數不足")
    event["remaining"] -= body.quantity
    booking = {
        "id": len(bookings) + 1,
        "user_id": CURRENT_USER,
        "event_id": body.event_id,
        "quantity": body.quantity,
        "status": "confirmed",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    bookings[booking["id"]] = booking
    return booking


@app.get("/v1/me/bookings")
def my_bookings(page: int = 1, size: int = 10):
    mine = [b for b in bookings.values() if b["user_id"] == CURRENT_USER]
    return paginate(mine, page, size)


@app.post("/v1/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int):
    booking = bookings.get(booking_id)
    if booking is None or booking["user_id"] != CURRENT_USER:
        raise HTTPException(404, "找不到訂單")
    if booking["status"] == "confirmed":
        booking["status"] = "cancelled"
        events[booking["event_id"]]["remaining"] += booking["quantity"]
    return booking
