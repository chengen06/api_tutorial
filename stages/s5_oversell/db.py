import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    starts_at TEXT NOT NULL,
    capacity INTEGER NOT NULL,
    remaining INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    event_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS idempotency_keys (
    user_id TEXT NOT NULL,
    key TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    status_code INTEGER,
    response_body TEXT,
    PRIMARY KEY (user_id, key)
);
"""

SEED = [
    (1, "Python 台北年會", "2027-03-20T09:00:00+08:00", 100, 100),
    (2, "限量工作坊", "2027-04-10T14:00:00+08:00", 1, 1),
    (3, "後端讀書會", "2027-05-05T19:00:00+08:00", 30, 30),
]


@contextmanager
def connect():
    # 開連線時才讀環境變數，測試才能換成暫存資料庫
    path = os.environ.get("BOOKING_DB") or Path(__file__).with_name("booking.db")
    # isolation_level=None：transaction 由我們自己控制，不讓 sqlite3 模組偷偷開
    conn = sqlite3.connect(path, timeout=5, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction():
    with connect() as conn:
        # IMMEDIATE：一開始就拿寫入鎖，同時間只有一個 transaction 能寫，其他人排隊
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")


def init():
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT OR IGNORE INTO events VALUES (?, ?, ?, ?, ?)", SEED)
