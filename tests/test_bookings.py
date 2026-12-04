import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from main import app

ALICE = {"Authorization": "Bearer alice-token"}
BOB = {"Authorization": "Bearer bob-token"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    # 每個測試一個全新的資料庫檔案；不用 :memory:，因為每條連線會各有一個空資料庫
    monkeypatch.setenv("BOOKING_DB", str(tmp_path / "test.db"))
    with TestClient(app) as c:  # with 才會執行 lifespan（建表）
        yield c


def book(client, key, event_id=1, quantity=1, user=ALICE):
    return client.post(
        "/v1/bookings",
        json={"event_id": event_id, "quantity": quantity},
        headers={**user, "Idempotency-Key": key},
    )


def remaining(client, event_id):
    return client.get(f"/v1/events/{event_id}").json()["remaining"]


def test_book_success(client):
    r = book(client, "k1", quantity=2)
    assert r.status_code == 201
    assert r.json()["status"] == "confirmed"
    assert remaining(client, 1) == 98


def test_sold_out(client):
    r = book(client, "k1", event_id=2, quantity=2)
    assert r.status_code == 409
    assert r.json()["code"] == "sold_out"
    assert remaining(client, 2) == 1


def test_same_idempotency_key_books_once(client):
    first, second = book(client, "k1"), book(client, "k1")
    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json() == second.json()
    assert remaining(client, 1) == 99


def test_same_key_different_body(client):
    book(client, "k1", quantity=1)
    assert book(client, "k1", quantity=2).status_code == 422


def test_cannot_cancel_other_users_booking(client):
    booking_id = book(client, "k1").json()["id"]
    assert client.post(f"/v1/bookings/{booking_id}/cancel", headers=BOB).status_code == 404
    assert remaining(client, 1) == 99


def test_cancel_twice_returns_seats_once(client):
    booking_id = book(client, "k1").json()["id"]
    for _ in range(2):
        r = client.post(f"/v1/bookings/{booking_id}/cancel", headers=ALICE)
        assert r.json()["status"] == "cancelled"
    assert remaining(client, 1) == 100


def race(client, keys):
    """讓所有請求同時出發，回傳每個 response。"""
    barrier = threading.Barrier(len(keys))

    def worker(key):
        barrier.wait()
        return book(client, key, event_id=2)

    with ThreadPoolExecutor(len(keys)) as pool:
        return list(pool.map(worker, keys))


def test_race_for_last_ticket(client):
    results = race(client, [f"k{i}" for i in range(10)])
    assert sorted(r.status_code for r in results) == [201] + [409] * 9
    assert remaining(client, 2) == 0


def test_race_with_same_key(client):
    results = race(client, ["same"] * 10)
    assert {r.status_code for r in results} == {201}
    assert len({r.json()["id"] for r in results}) == 1
    assert remaining(client, 2) == 0
