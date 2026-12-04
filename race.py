"""同時送 10 個訂票請求搶「限量工作坊」（活動 2，只有 1 張）。

用法：uv run python race.py             每個請求用不同的 Idempotency-Key（10 個人在搶）
      uv run python race.py --same-key  全部用同一個 key（一個請求被重送 10 次）
"""
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

import httpx

BASE = "http://127.0.0.1:8000"
N = 10
same_key = str(uuid.uuid4()) if "--same-key" in sys.argv else None
# 等 10 個執行緒都就位才一起送，競爭才夠激烈
barrier = threading.Barrier(N)


def book(_):
    headers = {"Authorization": "Bearer alice-token", "Idempotency-Key": same_key or str(uuid.uuid4())}
    barrier.wait()
    r = httpx.post(f"{BASE}/v1/bookings", json={"event_id": 2, "quantity": 1}, headers=headers, timeout=30)
    return r.status_code, r.json().get("id")


with ThreadPoolExecutor(N) as pool:
    results = list(pool.map(book, range(N)))

print("status codes:", sorted(code for code, _ in results))
print("order ids   :", sorted({i for _, i in results if i}))
print("remaining   :", httpx.get(f"{BASE}/v1/events/2").json()["remaining"])
