# API 入門與面試準備

給後端新鮮人、轉職者（會基本 Python），以及想搞懂串接的前端求職者（會基本 JavaScript）。跟做約 3 小時 50 分。

讀完你能：說明什麼是 API、替新題目設計 REST API、跑起訂票系統範例、回答常見追問。

**貫穿全文的比喻：餐廳點餐。** 前端是客人，API 是菜單加點餐窗口，後端是廚房，資料庫是倉庫。

**實測環境：** Windows 11、PowerShell 5.1、uv 0.13.5、Python 3.12.10、FastAPI 0.165.1、pytest 9.2.0（2026-12-04）。文中的輸出都是實際執行結果，時間、port 編號等在你的電腦上會不同。標示「未實測」的段落沒有跑過。

| 章 | 主題 | 時間 |
|---|---|---|
| 1 | 什麼是 API | 10 分 |
| 2 | HTTP 基礎 | 20 分 |
| 3 | API 風格 | 10 分 |
| 4 | 設計 REST API | 25 分 |
| 5 | 實作訂票系統 | 75 分 |
| 6 | 前端串接 | 25 分 |
| 7 | 測試與 API 文件 | 25 分 |
| 8 | 面試準備 | 25 分 |
| 9 | 練習 | 15 分 |

---

## 1. 什麼是 API

**目標：** 能用自己的話解釋 API。

**比喻：** 你在餐廳看菜單點餐，不需要走進廚房，也不需要知道廚師怎麼煮。菜單告訴你「能點什麼、要說什麼、會拿到什麼」。

**說明：** API（Application Programming Interface，應用程式介面）是一份**約定**：一個程式提供哪些功能、呼叫時要給什麼、會回什麼。呼叫的一方稱為 client（用戶端），提供功能的一方稱為 server（伺服器）。

API 不一定走網路。Python 的 `len()`、作業系統的開檔功能也是 API。本文講的是 **Web API**：透過 HTTP 呼叫的 API。其中一個可以呼叫的網址加動作，稱為 endpoint（端點）。

**比喻不成立的地方：**

- 服務生記得你是哪一桌。HTTP 是 stateless（無狀態），每個請求都要自己帶上身分。
- 你喊兩次「一份牛排」，服務生會跟你確認。伺服器預設會當成兩張單。
- 菜單可以含糊溝通。API 的欄位名稱或型別錯了，應該直接被拒絕。
- 廚房大致照順序出菜。伺服器同時處理很多請求，完成順序沒有保證。

**範例：**

```text
client                              server
  |  GET /v1/events/1                 |
  | --------------------------------> |  查資料庫
  |  200 OK  {"id":1,"remaining":98}  |
  | <-------------------------------- |
```

**面試怎麼講：** 「API 是程式之間的契約，讓呼叫方只依賴介面，不依賴實作。所以後端換資料庫，只要介面不變，前端不用改。」

**自我檢查：** 為什麼「後端把 SQLite 換成 PostgreSQL」不應該讓前端改程式？

<details><summary>參考答案</summary>前端依賴的是 API 約定（路徑、欄位、status code），資料庫是約定背後的實作。如果換資料庫會改變回應格式，代表實作細節漏到介面上了。</details>

---

## 2. HTTP 基礎

**目標：** 看得懂一次完整的 request 和 response。

**比喻：** 點餐單寫著「動作、品項、備註」，送回來的是「結果狀態、餐點」。

**說明：**

HTTP（HyperText Transfer Protocol）是 client 和 server 交換訊息的規則。

```text
POST /v1/bookings HTTP/1.1                    ← request line：method、路徑、版本
Host: 127.0.0.1:8000                          ← header：關於這次請求的附加資訊
Authorization: Bearer alice-token
Content-Type: application/json
                                              ← 空行
{"event_id":1,"quantity":2}                   ← body：資料本體
```

```text
HTTP/1.1 201 Created                          ← status line：版本、status code
content-type: application/json

{"id":1,"user_id":"alice","event_id":1,"quantity":2,"status":"confirmed", ...}
```

JSON（JavaScript Object Notation）是文字格式的資料表示法，長得像 Python 的 dict，但字串必須用雙引號，布林是 `true`／`false`，空值是 `null`。

### method

safe（安全）指請求不要求改變伺服器狀態；idempotent（冪等）指做一次和做很多次，對伺服器的**預期效果**相同。以下依 HTTP 規範（RFC 9110；PATCH 在 RFC 5789）：

| method | 常見用途 | safe | idempotent |
|---|---|---|---|
| GET | 讀取 | 是 | 是 |
| POST | 建立、或執行一個動作 | 否 | 否 |
| PUT | 整份取代 | 否 | 是 |
| PATCH | 部分修改 | 否 | 否（可以設計成是） |
| DELETE | 刪除 | 否 | 是 |

**重點：這是規範定義的語意，框架不會幫你保證。** 你的 PUT 如果寫成「每次呼叫庫存加 1」，它就不冪等，而且違反了規範的約定。冪等也不代表每次回應相同：DELETE 第一次回 204、第二次回 404，仍然是冪等的。

### status code

| code | 意思 | 本專案的用法 |
|---|---|---|
| 200 OK | 成功 | 查詢、取消 |
| 201 Created | 建立成功 | 訂票成功 |
| 400 Bad Request | 請求有問題 | 缺 `Idempotency-Key` |
| 401 Unauthorized | 不知道你是誰 | 缺 token 或 token 錯 |
| 403 Forbidden | 知道你是誰，但你不能做 | 本專案沒用到 |
| 404 Not Found | 找不到 | 活動不存在、訂單不是你的 |
| 409 Conflict | 和目前狀態衝突 | 票不足（慣例，不是規範指定） |
| 422 Unprocessable Content | 看得懂，但內容不合格 | 驗證失敗 |
| 429 Too Many Requests | 太頻繁 | 本專案未實作 |
| 500 | 伺服器自己出錯 | 未處理的例外 |
| 502／503／504 | 閘道錯誤／暫時無法服務／閘道逾時 | 部署後常見 |

記法：2xx 成功、3xx 轉址或快取、4xx 呼叫方的問題、5xx 伺服器的問題。

（Python 3.12 把 422 顯示成舊名稱 `Unprocessable Entity`，下面的實際輸出會看到。）

### 常見 header

| header | 用途 |
|---|---|
| `Content-Type` | 我送的 body 是什麼格式 |
| `Accept` | 我希望你回什麼格式 |
| `Authorization` | 身分憑證，常見寫法 `Bearer <token>` |
| `Cache-Control` | 能不能快取、快取多久 |

**範例：** 第 5 章啟動伺服器後，用 `curl.exe -i` 可以看到完整回應。PowerShell 的 `curl` 是別的指令的別名，**一定要打 `curl.exe`**。

**面試怎麼講：** 「status code 給程式判斷大類，body 裡的錯誤代碼給程式判斷細節，訊息文字給人看。我不會全部回 200 再用 body 表示失敗，因為快取、監控、重試機制都是看 status code。」

**自我檢查：** 401 和 403 差在哪？

<details><summary>參考答案</summary>401 是身分不明或憑證無效（authentication，認證），重新登入可能解決。403 是身分清楚但沒有權限（authorization，授權），重新登入通常沒用。</details>

---

## 3. API 風格

**目標：** 能說出 REST、GraphQL、RPC 何時適合。

**比喻：**

- REST：固定菜單，每道菜有編號，你用統一的動作（看、點、改、退）操作。
- GraphQL：自助餐夾菜，你列出要哪些欄位，一次拿齊。
- RPC：直接跟廚師說「幫我做這件事」，像呼叫一個函式。

**說明：**

| | REST | GraphQL | RPC（例：gRPC、JSON-RPC） |
|---|---|---|---|
| 中心概念 | 資源（名詞） | 查詢語言與型別 schema | 動作（函式呼叫） |
| 長相 | `GET /events/1` | `POST /graphql` 帶查詢字串（常見做法） | `CancelBooking(id=1)` |
| 優點 | 簡單、善用 HTTP 快取與 status code | client 決定要哪些欄位、少跑幾趟 | 效能好（gRPC 用二進位格式）、介面嚴格 |
| 代價 | 容易拿太多或太少欄位 | 快取、權限、查詢成本控制較複雜 | 瀏覽器直接用 gRPC 需要額外轉接 |
| 適合 | 對外公開 API、一般 CRUD | 多種前端、資料關聯複雜 | 內部服務之間 |

CRUD 是 Create、Read、Update、Delete 四種基本操作的縮寫。

REST 嚴格來說是一組架構限制（Roy Fielding 的論文），包含用超連結驅動操作（HATEOAS）。業界說的「REST API」多半只做到「資源路徑 + HTTP method + status code」。

**範例：** 取消訂單在 RPC 很自然（`CancelBooking`）。在 REST 裡「取消」不是名詞，常見兩種做法：`DELETE /bookings/1`，或 `POST /bookings/1/cancel`。本專案選後者，因為訂單紀錄要保留；這是取捨，不是標準答案。

**面試怎麼講：** 「我預設用 REST，因為生態成熟、好除錯。如果 app 和網頁需要的欄位差很多，考慮 GraphQL；服務間高頻呼叫考慮 gRPC。」

**自我檢查：** 手機首頁要打 6 支 REST API 才畫得出來，有哪些解法？

<details><summary>參考答案</summary>做一支專為首頁彙整的 endpoint（常稱 BFF，Backend for Frontend）、支援在查詢參數指定展開關聯資料，或導入 GraphQL。先量測再決定，不要為一個頁面就換整套架構。</details>

---

## 4. 設計 REST API

**目標：** 拿到新題目知道照什麼順序拆。

**比喻：** 開餐廳先決定賣什麼（需求）、食材有哪些（實體）、菜單怎麼編（路徑）、點錯了怎麼回覆（錯誤格式）。

**說明（以訂票系統逐步示範）：**

### 4.1 需求

查活動列表、查單一活動、訂票、查自己的訂單、取消訂單。

先問清楚：一次最多訂幾張？（本專案 4 張）要登入嗎？（看活動不用，訂票要）取消後紀錄要保留嗎？（要）票賣完怎麼辦？（拒絕，不做候補）

### 4.2 實體

- `events(id, name, starts_at, capacity, remaining)`
- `bookings(id, user_id, event_id, quantity, status, created_at)`

### 4.3 資源與路徑

慣例：路徑用名詞複數，階層表示從屬，不要放動詞（取消這類「動作」是常見例外）。

- `/v1/events`、`/v1/events/{event_id}`
- `/v1/bookings`、`/v1/bookings/{booking_id}/cancel`
- `/v1/me/bookings`：「我的」由 token 決定，不讓使用者在網址填 user_id

### 4.4 method 與規格表

| method | 路徑 | 認證 | 參數 | 成功 | 錯誤 |
|---|---|---|---|---|---|
| GET | `/v1/events` | 否 | query：`page`（1～10000）、`size`（1～50，預設 10） | 200 分頁格式 | 422 |
| GET | `/v1/events/{event_id}` | 否 | path | 200 | 404、422 |
| POST | `/v1/bookings` | Bearer | header：`Idempotency-Key`；body：`event_id`、`quantity`（1～4） | 201 | 400、401、404、409、422 |
| GET | `/v1/me/bookings` | Bearer | query：`page`、`size` | 200 分頁格式 | 401、422 |
| POST | `/v1/bookings/{booking_id}/cancel` | Bearer | path | 200 | 401、404、422 |

### 4.5 參數放哪

| 位置 | 放什麼 | 例子 |
|---|---|---|
| path | 指出是**哪一個**資源 | `/events/1` |
| query | 篩選、排序、分頁 | `?page=2&size=10` |
| body | 要建立或修改的**內容** | `{"event_id":1,"quantity":2}` |
| header | 和資源內容無關的附加資訊 | `Authorization`、`Idempotency-Key` |

密碼和 token 不要放在網址上，網址常被寫進 log。

### 4.6 回應與錯誤格式

錯誤格式採 RFC 9457（Problem Details），`Content-Type` 是 `application/problem+json`。`code` 是我們自己加的欄位（規範允許擴充），讓前端不用比對中文訊息：

```json
{"type":"about:blank","title":"Conflict","status":409,"code":"sold_out","detail":"剩餘票數不足"}
```

很多公司用自訂格式。重點是**整個 API 一致**。

取消別人的訂單回 **404** 而不是 403：不透露那張訂單存在。兩者都有人用，面試時講得出理由就好。

### 4.7 分頁

| 方式 | 寫法 | 優點 | 缺點 |
|---|---|---|---|
| offset（本專案） | `?page=3&size=10` | 簡單、可跳頁 | 頁數很深時變慢；資料增刪時可能重複或漏掉 |
| cursor | `?after=<上一頁最後的 id>&size=10` | 穩定、深頁也快（有索引時） | 不能直接跳到第 N 頁 |

cursor 的查詢大致是 `SELECT ... WHERE id > ? ORDER BY id LIMIT ?`（未實測）。

`size` 一定要有上限，否則一個請求就能拉走整張表。

### 4.8 版本控制

本專案把版本放在路徑（`/v1`），也有人放在 header。這是慣例，HTTP 沒有規定。新增選填欄位通常不算破壞性變更；刪欄位、改型別、改語意才需要新版本。

**面試怎麼講：** 照上面順序講：需求與限制 → 實體 → 路徑與 method → 錯誤 → 分頁、版本 → 併發與重送。

**自我檢查：** 「查某活動的所有訂單」（給主辦方看）路徑怎麼設計？還要考慮什麼？

<details><summary>參考答案</summary>GET /v1/events/{event_id}/bookings。需要分頁，並檢查呼叫者是不是該活動的主辦方（授權），回應不要包含不必要的個資。</details>

---

## 5. 從零實作訂票系統

**目標：** 跑起範例，並說得出每一層解決什麼問題。

**比喻：** 先開得了店（最小版），再蓋倉庫（資料庫）、檢查點單（驗證）、認人（認證）、防重複下單（Idempotency-Key）、防最後一份賣兩次（防超賣）。

**說明：** FastAPI 是 Python 的 Web 框架；uvicorn 是執行它的伺服器；SQLite 是一個檔案就是資料庫的引擎；uv 是管理 Python 版本與套件的工具。

### 5.0 目錄與安裝

```text
api_tutorial\
├─ tutorial.md
├─ pyproject.toml
├─ uv.lock
├─ .python-version       # 3.12
├─ race.py               # 併發搶票示範
├─ stages\
│  ├─ s0_minimal\        main.py
│  ├─ s1_database\       main.py db.py
│  ├─ s2_validation\     main.py db.py schemas.py errors.py
│  ├─ s3_auth\           + auth.py
│  ├─ s4_idempotency\    改 main.py、db.py
│  └─ s5_oversell\       改 main.py（最終版）
├─ frontend\index.html
└─ tests\test_bookings.py
```

每個階段的資料夾都是可直接執行的完整版本。資料庫檔 `booking.db` 會建在該階段資料夾裡，刪掉它就重置。

**拿到這個資料夾的話**，在 `api_tutorial` 裡執行：

```powershell
uv sync
```

**想從零建立的話**（需要先安裝 [uv](https://docs.astral.sh/uv/)）：

```powershell
uv init --bare --python 3.12 api_tutorial
```

```powershell
cd api_tutorial
```

固定用 3.12（少了這步，uv 可能挑你電腦上更新的版本）：

```powershell
uv python pin 3.12
```

```powershell
uv add fastapi uvicorn
```

```powershell
uv add --dev pytest httpx
```

再把下面這段加到 `pyproject.toml` 最後（第 7 章測試用）：

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["stages/s5_oversell"]
```

**啟動指令**（換階段就換資料夾名稱；`Ctrl+C` 停止）：

```powershell
uv run uvicorn main:app --app-dir stages\s0_minimal --reload --reload-dir stages\s0_minimal
```

`--reload` 是存檔後自動重啟，兩個資料夾參數要一起換。不加 `--reload-dir` 的話它會連 `.venv` 一起監看，實測閒置時 10 秒用掉約 5.9 秒 CPU。

**驗證前，開第二個 PowerShell 視窗**，先讓中文正常顯示，再定義兩個變數：

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
```

```powershell
$U = "http://127.0.0.1:8000"
```

```powershell
$J = '{"event_id":1,"quantity":2}'
```

送 JSON 用「管線 + `--data-binary "@-"`」，可以避開 PowerShell 5.1 傳雙引號給外部程式時的問題：

```powershell
$J | curl.exe -i -X POST "$U/v1/bookings" -H "Content-Type: application/json" --data-binary "@-"
```

注意兩件事：

- 管線預設用 ASCII 傳資料，body 裡的中文會變成問號（未實測）。本文的 body 都是英數字。
- `Invoke-RestMethod` 在 5.1 讀這個 API 的中文會變亂碼（回應沒有標 charset）。實測：`name : Python å°åå¹´æ`。所以本文用 `curl.exe`。

### 5.1 階段 0：最小版

資料放在記憶體，使用者寫死是 `alice`。檔案 `stages\s0_minimal\main.py`：

```python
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
```

**驗證：**

```powershell
curl.exe -i "$U/v1/events?page=1&size=2"
```

```text
HTTP/1.1 200 OK
content-type: application/json

{"items":[{"id":1,"name":"Python 台北年會","starts_at":"2027-03-20T09:00:00+08:00","capacity":100,"remaining":100},{"id":2,"name":"限量工作坊","starts_at":"2027-04-10T14:00:00+08:00","capacity":1,"remaining":1}],"page":1,"size":2,"total":3}
```

（輸出省略 `date`、`server`、`content-length`，以下同。）訂票（上面的 `$J` 指令）：

```text
HTTP/1.1 201 Created

{"id":1,"user_id":"alice","event_id":1,"quantity":2,"status":"confirmed","created_at":"2026-12-04T02:52:39.251735+00:00"}
```

```powershell
curl.exe -i -X POST "$U/v1/bookings/1/cancel"
```

```text
HTTP/1.1 200 OK

{"id":1,"user_id":"alice","event_id":1,"quantity":2,"status":"cancelled","created_at":"2026-12-04T02:52:39.251735+00:00"}
```

**現在故意送壞資料：**

```powershell
'{"event_id":1,"quantity":-50}' | curl.exe -i -X POST "$U/v1/bookings" -H "Content-Type: application/json" --data-binary "@-"
```

```text
HTTP/1.1 201 Created

{"id":2,"user_id":"alice","event_id":1,"quantity":-50,"status":"confirmed", ...}
```

```powershell
curl.exe -i "$U/v1/events/1"
```

```text
{"id":1,"name":"Python 台北年會", ... "capacity":100,"remaining":150}
```

容量 100 的活動剩 150 張。型別正確不代表值合理，階段 2 修。

### 5.2 階段 1：資料庫

重啟後記憶體資料會消失，改用標準庫 `sqlite3`。所有使用者的值都用 `?` 參數傳入，不要用字串組 SQL（避免 SQL injection，把輸入當成 SQL 執行的攻擊）。

transaction（交易）是一組「全部成功或全部不算」的資料庫操作。這一階段還沒用它。

檔案 `stages\s1_database\db.py`：

```python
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


def init():
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT OR IGNORE INTO events VALUES (?, ?, ?, ?, ?)", SEED)
```

檔案 `stages\s1_database\main.py`：

```python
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
```

注意 endpoint 用 `def` 而不是 `async def`：`sqlite3` 是阻塞呼叫，寫在 `async def` 裡會卡住整個事件迴圈；`def` 會由 FastAPI 丟到 thread pool 執行。

**驗證：** 訂一張票，`Ctrl+C` 停掉伺服器，重新啟動，再查：

```powershell
curl.exe -i "$U/v1/me/bookings"
```

```text
HTTP/1.1 200 OK

{"items":[{"id":1,"user_id":"alice","event_id":1,"quantity":2,"status":"confirmed","created_at":"2026-12-04T02:52:41.801196+00:00"}],"page":1,"size":10,"total":1}
```

### 5.3 階段 2：輸入驗證與錯誤格式

Pydantic 是用型別宣告來驗證資料的函式庫。所有輸入在入口就檢查。

新檔案 `schemas.py`：

```python
from typing import Annotated, Literal

from fastapi import Path, Query
from pydantic import BaseModel, ConfigDict, Field

# SQLite 整數是 64 bit，超過會變成 500，所以在入口擋掉
MAX_ID = 2**63 - 1

Id = Annotated[int, Path(ge=1, le=MAX_ID)]
Page = Annotated[int, Query(ge=1, le=10_000)]
Size = Annotated[int, Query(ge=1, le=50)]


class BookingIn(BaseModel):
    # 打錯欄位名稱要報錯，不要默默忽略
    model_config = ConfigDict(extra="forbid")

    event_id: int = Field(ge=1, le=MAX_ID)
    quantity: int = Field(ge=1, le=4)


class EventOut(BaseModel):
    id: int
    name: str
    starts_at: str
    capacity: int
    remaining: int


class BookingOut(BaseModel):
    id: int
    user_id: str
    event_id: int
    quantity: int
    status: Literal["confirmed", "cancelled"]
    created_at: str


class EventPage(BaseModel):
    items: list[EventOut]
    page: int
    size: int
    total: int


class BookingPage(BaseModel):
    items: list[BookingOut]
    page: int
    size: int
    total: int


class Problem(BaseModel):
    type: str
    title: str
    status: int
    code: str
    detail: str
    errors: list[dict] | None = None
```

新檔案 `errors.py`：

```python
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
```

`db.py` 不變。`main.py` 的改動（完整檔案在 `stages\s2_validation\main.py`）：

1. 刪掉本地的 `BookingIn`，改成匯入，並掛上錯誤處理：

```python
import db
import errors
from errors import ApiError, documented
from schemas import BookingIn, BookingOut, BookingPage, EventOut, EventPage, Id, Page, Size

# ...lifespan 不變...
app = FastAPI(title="訂票系統 s2", lifespan=lifespan)
errors.install(app)
```

2. 三種 `HTTPException` 換成 `ApiError`：

```python
raise ApiError(404, "event_not_found", "找不到活動")
raise ApiError(404, "booking_not_found", "找不到訂單")
raise ApiError(409, "sold_out", "剩餘票數不足")
```

3. 參數型別換成有限制的版本，並宣告回應格式：

```python
@app.get("/v1/events", response_model=EventPage, responses=documented(422))
def list_events(page: Page = 1, size: Size = 10):

@app.get("/v1/events/{event_id}", response_model=EventOut, responses=documented(404, 422))
def get_event(event_id: Id):

@app.post("/v1/bookings", status_code=201, response_model=BookingOut, responses=documented(404, 409, 422))
def create_booking(body: BookingIn):

@app.get("/v1/me/bookings", response_model=BookingPage, responses=documented(422))
def my_bookings(page: Page = 1, size: Size = 10):

@app.post("/v1/bookings/{booking_id}/cancel", response_model=BookingOut, responses=documented(404, 422))
def cancel_booking(booking_id: Id):
```

**驗證：** 再送一次 `quantity:-50`：

```text
HTTP/1.1 422 Unprocessable Entity
content-type: application/problem+json

{"type":"about:blank","title":"Unprocessable Entity","status":422,"code":"validation_error","detail":"輸入資料不符合規格","errors":[{"field":"body.quantity","message":"Input should be greater than or equal to 1"}]}
```

多送一個欄位 `{"event_id":1,"quantity":1,"qty":3}`：

```text
{... "errors":[{"field":"body.qty","message":"Extra inputs are not permitted"}]}
```

打不存在的活動與路徑：

```text
{"type":"about:blank","title":"Not Found","status":404,"code":"event_not_found","detail":"找不到活動"}
{"type":"about:blank","title":"Not Found","status":404,"code":"http_error","detail":"Not Found"}
```

限制：Pydantic 預設會把 `"2"` 轉成 `2`。未預期的例外仍回純文字 500，正式專案要再加處理與 log。

### 5.4 階段 3：認證與授權

認證（authentication）：你是誰。授權（authorization）：你能做什麼。

**這裡的固定 token 只能教學用。** 正式環境要用隨機產生、會過期、可撤銷的憑證（session，或 OAuth 2.0／OpenID Connect 這類標準流程），密鑰不能寫進原始碼，而且一定要走 HTTPS。

新檔案 `auth.py`：

```python
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from errors import ApiError

# 僅供教學：正式環境的 token 要隨機產生、會過期、可撤銷，而且不能寫在原始碼裡
TOKENS = {"alice-token": "alice", "bob-token": "bob"}

# auto_error=False：缺 token 時由我們回應，錯誤格式才會一致
bearer = HTTPBearer(auto_error=False)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    user = TOKENS.get(credentials.credentials) if credentials else None
    if user is None:
        raise ApiError(401, "unauthorized", "缺少或無效的 token", {"WWW-Authenticate": "Bearer"})
    return user
```

`main.py` 的改動：

```python
import os
import time
from fastapi import Depends, FastAPI
from auth import current_user
# 刪掉 CURRENT_USER；三個需要登入的 endpoint 加上參數，原本用 CURRENT_USER 的地方改用 user
def create_booking(body: BookingIn, user: str = Depends(current_user)):
def my_bookings(page: Page = 1, size: Size = 10, user: str = Depends(current_user)):
def cancel_booking(booking_id: Id, user: str = Depends(current_user)):
# 這三個的 documented(...) 都加上 401
```

另外在 `create_booking` 的「票數檢查」和「扣票」之間加一行，之後示範超賣用：

```python
        # 教學用：放大「查」和「寫」之間的空檔，讓超賣容易重現（預設 0 秒）
        time.sleep(float(os.environ.get("RACE_DELAY", "0")))
```

授權檢查就是查訂單時的 `WHERE id = ? AND user_id = ?`。只檢查「有登入」而沒檢查「是不是你的」，是很常見的漏洞（IDOR／BOLA）。

**驗證：**

```powershell
$A = "Authorization: Bearer alice-token"
```

```powershell
$B = "Authorization: Bearer bob-token"
```

不帶 token 訂票：

```text
HTTP/1.1 401 Unauthorized
www-authenticate: Bearer
content-type: application/problem+json

{"type":"about:blank","title":"Unauthorized","status":401,"code":"unauthorized","detail":"缺少或無效的 token"}
```

alice 訂票（得到訂單 1）後，bob 嘗試取消：

```powershell
$J | curl.exe -i -X POST "$U/v1/bookings" -H "Content-Type: application/json" -H $A --data-binary "@-"
```

```powershell
curl.exe -i -X POST "$U/v1/bookings/1/cancel" -H $B
```

```text
HTTP/1.1 404 Not Found

{"type":"about:blank","title":"Not Found","status":404,"code":"booking_not_found","detail":"找不到訂單"}
```

**重現超賣。** 停掉伺服器，刪掉資料庫，帶延遲重啟：

```powershell
Remove-Item stages\s3_auth\booking.db
```

```powershell
$env:RACE_DELAY = "0.2"; uv run uvicorn main:app --app-dir stages\s3_auth
```

另一個視窗同時送 10 個請求搶「只有 1 張」的工作坊（`race.py` 在專案根目錄）：

```powershell
uv run python race.py
```

```text
status codes: [201, 201, 201, 201, 201, 201, 201, 201, 201, 201]
order ids   : [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
remaining   : -9
```

1 張票賣了 10 次。原因：10 個請求都先讀到 `remaining = 1`，各自判斷「夠」，然後各自扣。

做完記得清掉環境變數：

```powershell
Remove-Item Env:RACE_DELAY
```

### 5.5 階段 4：Idempotency-Key

**問題：** 訂票請求送出後逾時，你不知道成功了沒。重送可能訂兩次。

**解法：** client 每「一次購買意圖」產生一個唯一的 key，重送沿用。server 記下 key 和結果，看到同一個 key 就回上次的結果。

`Idempotency-Key` 是業界慣例（Stripe 等採用）。IETF 有草案 `draft-ietf-httpapi-idempotency-key-header`，2026-12-04 查到是 -09 版，**仍是草案，不是 RFC**。草案建議缺 key 回 400、同 key 不同內容回 422、原請求還在處理中回 409。**本範例和草案有兩點不同：**

- 草案規定值是帶雙引號的字串（Structured Fields），本範例照業界常見做法收原始字串。
- 本範例不回 409：併發的請求會排隊等第一個完成，再拿到相同結果。

`db.py` 在 `SCHEMA` 加一張表，並新增 `transaction()`：

```sql
CREATE TABLE IF NOT EXISTS idempotency_keys (
    user_id TEXT NOT NULL,
    key TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    status_code INTEGER,
    response_body TEXT,
    PRIMARY KEY (user_id, key)
);
```

```python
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
```

`main.py` 新增匯入，並整段換掉 `create_booking`：

```python
import hashlib
import json
from typing import Annotated

from fastapi import Depends, FastAPI, Header
from fastapi.responses import JSONResponse
```

```python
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
        booking = dict(conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone())
        conn.execute(
            "UPDATE idempotency_keys SET status_code = 201, response_body = ? WHERE user_id = ? AND key = ?",
            (json.dumps(booking), user, idempotency_key),
        )
    # 離開 with（COMMIT 成功）之後才回應
    return booking
```

**同一個 key 併發到達時：** 第一個拿到寫入鎖；其他的卡在 `BEGIN IMMEDIATE` 排隊。等它們進來時，第一個已經 commit，`INSERT` 因唯一鍵衝突沒寫入，於是讀出結果原樣回傳。

設計取捨：

- 只儲存成功結果。失敗（例如售完）會 rollback，key 沒留下，重送時重新判斷。
- key 以 `(user_id, key)` 區分，別人用同樣的字串拿不到你的結果。
- 回傳的是**當時**的結果。訂單後來取消了，重送仍回 `confirmed`。
- 沒做 key 過期清除。
- 排隊超過 5 秒（`timeout=5`）會失敗成 500（未實測）。
- **這個做法只適用於「所有副作用都在同一個資料庫」。** 如果中途要呼叫外部金流，不能抱著寫入鎖等網路；要先 commit 一筆 `processing` 狀態的 key，後到的請求回 409，並處理程序中途掛掉的卡單。本範例沒實作。

**驗證：**

```powershell
$K = "Idempotency-Key: demo-001"
```

```powershell
$J | curl.exe -i -X POST "$U/v1/bookings" -H "Content-Type: application/json" -H $A -H $K --data-binary "@-"
```

不帶 `-H $K`：

```text
HTTP/1.1 400 Bad Request

{"type":"about:blank","title":"Bad Request","status":400,"code":"idempotency_key_required","detail":"請帶 Idempotency-Key header"}
```

帶 key 送兩次，兩次都是同一張訂單（`id` 和 `created_at` 完全相同）：

```text
HTTP/1.1 201 Created

{"id":1,"user_id":"alice","event_id":1,"quantity":2,"status":"confirmed","created_at":"2026-12-04T02:52:56.759129+00:00"}
```

同一個 key、改成 `quantity:3`：

```text
HTTP/1.1 422 Unprocessable Entity

{... "code":"idempotency_key_reused","detail":"同一個 Idempotency-Key 不能用在不同內容"}
```

10 個請求用同一個 key 同時到達：

```powershell
uv run python race.py --same-key
```

```text
status codes: [201, 201, 201, 201, 201, 201, 201, 201, 201, 201]
order ids   : [2]
remaining   : 0
```

**注意一個容易誤會的地方：** 在這一版用 `RACE_DELAY=0.2` 啟動、跑不同 key 的 `race.py`，也只會成功一張：

```text
status codes: [201, 409, 409, 409, 409, 409, 409, 409, 409, 409]
order ids   : [1]
remaining   : 0
```

「先查再寫」還在，只是被 `BEGIN IMMEDIATE` 蓋住了：SQLite 同時間只允許一個寫入者。換成 PostgreSQL 的預設隔離等級（READ COMMITTED），包在 transaction 裡的「先查再寫」**照樣會超賣**（未實測，依 PostgreSQL 文件描述的行為推論）。下一步要讓防超賣不依賴這個特性。

### 5.6 階段 5：防超賣（最終版）

**解法：條件更新。** 把「檢查」和「扣除」寫成同一句 SQL，用影響筆數判斷成敗。

`main.py` 的 `create_booking` 裡，把「先查再寫」那段（含 `time.sleep`）換成：

```python
        # 檢查和扣票是同一句 SQL，中間沒有別人可以插隊
        taken = conn.execute(
            "UPDATE events SET remaining = remaining - ? WHERE id = ? AND remaining >= ?",
            (body.quantity, body.event_id, body.quantity),
        ).rowcount
        if not taken:
            find_event(conn, body.event_id)  # 活動不存在回 404
            raise ApiError(409, "sold_out", "剩餘票數不足")
```

取消也有一樣的問題：兩個同時的取消都看到 `confirmed`，票會被加回兩次。整個換成：

```python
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
```

再刪掉不用的 `import os`、`import time`，並加上第 6 章需要的 CORS 設定：

```python
from fastapi.middleware.cors import CORSMiddleware

errors.install(app)
# 只放行教學用前端的來源；Authorization、Idempotency-Key 要列出來，preflight 才會過
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)
```

可以再加資料庫約束 `CHECK (remaining >= 0)` 當最後防線（本範例沒加）。

**驗證：** 刪掉 `stages\s5_oversell\booking.db`、啟動 s5、跑 `uv run python race.py`：

```text
status codes: [201, 409, 409, 409, 409, 409, 409, 409, 409, 409]
order ids   : [1]
remaining   : 0
```

接著取消兩次，再查活動 2：

```powershell
curl.exe -i -X POST "$U/v1/bookings/1/cancel" -H $A
```

```text
HTTP/1.1 200 OK

{"id":1,"user_id":"alice","event_id":2,"quantity":1,"status":"cancelled", ...}
（第二次回應相同）

{"id":2,"name":"限量工作坊", ... "capacity":1,"remaining":1}
```

**面試怎麼講：** 「超賣是 race condition（競態條件，結果取決於誰先誰後）。我用條件更新讓檢查和扣減原子化（不可分割），重送用 Idempotency-Key 處理。這兩個是不同問題：一個防很多人搶，一個防同一人重送。」

**自我檢查：** 把程式改成「先 `SELECT remaining`，再 `UPDATE ... SET remaining = <算好的值>`」會怎樣？

<details><summary>參考答案</summary>在沒有鎖保護時，兩個請求讀到同一個舊值，後寫的覆蓋先寫的（lost update），剩餘數看起來正常，但訂單數超過票數。比本章的負數更難發現。</details>

---

## 6. 前端怎麼串

**目標：** 正確處理 loading、4xx、5xx、逾時重試與 CORS。

**比喻：** 點完餐要等（loading）；點了沒有的菜（4xx）再喊一次沒用；廚房出狀況（5xx）可以等一下再問；怕重複下單就報同一張單號。

**說明：**

CORS（Cross-Origin Resource Sharing）是瀏覽器的規則：網頁要讀取另一個 origin（協定 + 網域 + port）的回應，需要對方的 header 同意。前端在 `localhost:5500`、API 在 `127.0.0.1:8000` 或 `localhost:8000` 都算跨來源。

帶 `Authorization` 或 `Idempotency-Key` 的請求，瀏覽器會先送一個 `OPTIONS` 詢問，稱為 preflight（預檢）。實測 s5：

```powershell
curl.exe -i -X OPTIONS "$U/v1/bookings" -H "Origin: http://localhost:5500" -H "Access-Control-Request-Method: POST" -H "Access-Control-Request-Headers: authorization,content-type,idempotency-key"
```

```text
HTTP/1.1 200 OK
access-control-allow-methods: GET, POST
access-control-max-age: 600
access-control-allow-headers: Accept, Accept-Language, Authorization, Content-Language, Content-Type, Idempotency-Key
access-control-allow-origin: http://localhost:5500
```

把 `Origin` 換成 `http://evil.example`：

```text
HTTP/1.1 400 Bad Request

Disallowed CORS origin
```

**CORS 不是 API 的防護。** 它只約束瀏覽器，`curl` 完全不受影響。認證和授權還是要做。

**程式碼：** `frontend\index.html` 的核心是這個函式：

```javascript
const BASE = "http://localhost:8000";
const TOKEN = "alice-token"; // 僅供教學：前端原始碼裡的任何東西，使用者都看得到

class ApiError extends Error {
  constructor(status, problem) {
    super(problem?.detail ?? `HTTP ${status}`);
    this.status = status;
    this.code = problem?.code;
  }
}

async function api(path, { method = "GET", body, idempotencyKey, timeout = 5000, retries = 2 } = {}) {
  const headers = { Authorization: `Bearer ${TOKEN}` };
  if (body) headers["Content-Type"] = "application/json";
  if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
  // 只有重送也不會產生副作用的請求才自動重試
  const attempts = method === "GET" || idempotencyKey ? retries + 1 : 1;

  for (let i = 1; ; i++) {
    try {
      const res = await fetch(BASE + path, {
        method,
        headers,
        body: body && JSON.stringify(body),
        signal: AbortSignal.timeout(timeout),
      });
      // fetch 收到 4xx、5xx 不會 throw，要自己看 res.ok
      if (res.ok) return await res.json();
      throw new ApiError(res.status, await res.json().catch(() => null));
    } catch (err) {
      // 4xx 重送結果一樣；5xx、逾時、斷線才值得再試
      const retryable = !(err instanceof ApiError) || err.status >= 500;
      if (!retryable || i >= attempts) throw err;
      await sleep(500 * 2 ** (i - 1) + Math.random() * 200);
    }
  }
}
```

重點：

- `fetch` 只有網路層失敗（含 CORS 被擋、逾時中止）才 reject。4xx、5xx 要看 `res.ok`。
- 重試用 exponential backoff（每次等待加倍）加 jitter（隨機抖動），避免大家同時重打。
- key 在「使用者按下購買」時產生，不是在每次重試時產生。結果不明時保留，使用者再按一次仍沿用。`index.html` 的 `book()` 函式內：

```javascript
    pendingKeys[eventId] ??= crypto.randomUUID();
    try {
      await api("/v1/bookings", {
        method: "POST",
        body: { event_id: eventId, quantity: 1 },
        idempotencyKey: pendingKeys[eventId],
      });
      delete pendingKeys[eventId];
    } catch (err) {
      // 4xx 代表伺服器明確拒絕；其他情況不知道成不成功，保留 key
      if (err instanceof ApiError && err.status < 500) delete pendingKeys[eventId];
      throw err;
    }
```

- `pendingKeys` 只存在記憶體，重新整理頁面就沒了。
- loading 期間停用按鈕防連點；顯示文字用 `textContent` 而不是 `innerHTML`，避免 XSS（把資料當成程式碼執行的攻擊）。
- 429 正式專案應依 `Retry-After` 等待，本範例沒處理。

**驗證：** 一個視窗跑 s5，另一個視窗跑：

```powershell
uv run python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

打開 `http://localhost:5500`。實測畫面訊息：

| 操作 | 畫面顯示 |
|---|---|
| 訂「限量工作坊」 | `訂票成功`，剩餘變 0 |
| 再訂一次 | `剩餘票數不足` |
| 按「取消」 | `已取消`，剩餘回到 1 |
| 停掉 API 再按訂票 | `連不上伺服器（也可能是被 CORS 擋下，請看 Console）` |

瀏覽器不會告訴 JavaScript「是不是 CORS 擋的」，所以訊息只能這樣寫。逾時和 5xx 分支未實測。

**面試怎麼講：** 「我把錯誤分三類：4xx 顯示原因讓使用者修正；5xx 和網路錯誤做有限次數的退避重試；寫入操作只有帶 Idempotency-Key 才重試。」

**自我檢查：** Postman 打得通、瀏覽器打不通，最可能是什麼？怎麼查？

<details><summary>參考答案</summary>CORS。看瀏覽器 Console 的錯誤和 Network 分頁的 OPTIONS 請求，確認回應有沒有允許你的 origin、method、header。要在 server 端修。</details>

---

## 7. 測試與 API 文件

**目標：** 會用 `/docs` 手動驗證，會用 pytest 自動驗證。

**比喻：** `/docs` 是試吃，pytest 是每天開店前照清單檢查。

### 7.1 用 /docs

FastAPI 依程式碼產生 OpenAPI（描述 API 的標準格式）文件，`/docs` 是它的互動介面（Swagger UI）。啟動 s5 後開 `http://127.0.0.1:8000/docs`。畫面的程式從 CDN 下載，需要網路。

**看懂結構：** 點開任一 endpoint：

- **Parameters**：path、query、header 參數，旁邊標型別和限制。
- **Request body**：切到 **Schema** 看每個欄位的型別與範圍；有紅色 `required` 的必填。
- **Responses**：每個 status code 的回應結構。
- 頁面底部 **Schemas**：所有資料模型。

**帶 token：** 按右上角 **Authorize** → `Value` 填 `alice-token`（**不要**加 `Bearer`）→ **Authorize** → **Close**。有鎖頭的 endpoint 之後會自動帶上。

**帶 Idempotency-Key：** 展開 `POST /v1/bookings` → **Try it out** → `idempotency-key` 欄位填 `docs-demo-1` → 編輯 body → **Execute**。

欄位名稱是小寫沒關係，HTTP header 不分大小寫。它標示為可以是 null，是因為我們自己檢查必填（才能回 400）。

**看結果：** `Curl` 區塊是實際送出的請求，`Server response` 是實際回應。實測：

```text
curl -X 'POST' \
  'http://localhost:8000/v1/bookings' \
  -H 'accept: */*' \
  -H 'idempotency-key: docs-demo-1' \
  -H 'Authorization: Bearer alice-token' \
  -H 'Content-Type: application/json' \
  -d '{
  "event_id": 1,
  "quantity": 1
}'

201
{"id": 2, "user_id": "alice", "event_id": 1, "quantity": 1, "status": "confirmed", ...}
```

照順序做一遍其他 endpoint：

| endpoint | 填什麼 | 預期 |
|---|---|---|
| `GET /v1/events` | `page=1`、`size=2` | 200，兩筆 |
| `GET /v1/events/{event_id}` | `999` | 404 |
| `GET /v1/me/bookings` | 預設值 | 200，看得到剛才的訂單 |
| `POST /v1/bookings/{booking_id}/cancel` | 你的訂單 id | 200，`cancelled` |

這張表是依規格列的預期結果；實際在 `/docs` 畫面上點過的只有 `POST /v1/bookings`。其餘行為由前面的 `curl` 與第 7.2 節測試驗證。

一個小落差：`/docs` 把錯誤回應的 media type 標成 `application/json`，實際回的是 `application/problem+json`。

### 7.2 用 pytest

pytest 是 Python 的測試框架。FastAPI 的 `TestClient` 讓你不啟動伺服器就能呼叫 API。

`tests\test_bookings.py`：

```python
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
```

```powershell
uv run pytest -v
```

```text
collected 8 items

tests/test_bookings.py::test_book_success PASSED                         [ 12%]
tests/test_bookings.py::test_sold_out PASSED                             [ 25%]
tests/test_bookings.py::test_same_idempotency_key_books_once PASSED      [ 37%]
tests/test_bookings.py::test_same_key_different_body PASSED              [ 50%]
tests/test_bookings.py::test_cannot_cancel_other_users_booking PASSED    [ 62%]
tests/test_bookings.py::test_cancel_twice_returns_seats_once PASSED      [ 75%]
tests/test_bookings.py::test_race_for_last_ticket PASSED                 [ 87%]
tests/test_bookings.py::test_race_with_same_key PASSED                   [100%]

StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
======================== 8 passed, 1 warning in 1.66s =========================
```

（輸出有節錄。）那個警告表示 Starlette（FastAPI 底層）建議改用 `httpx2`；本文沒有改，也沒測過換掉後的行為。

**併發測試要先證明它抓得到錯。** 拿同一份測試跑有漏洞的 s3：

```powershell
uv run pytest -q -o pythonpath=stages/s3_auth -k race_for_last
```

實測連跑 5 次，5 次都失敗（`1 failed`），而 s5 全套連跑 5 次都是 `8 passed`。併發測試本質上看時機，在別的機器上抓到的機率可能不同。

**面試怎麼講：** 「我測正常路徑、邊界、權限和併發。併發測試除了看 status code，也檢查最後的庫存。」

**自我檢查：** `test_race_for_last_ticket` 只斷言「剛好一個 201」夠嗎？

<details><summary>參考答案</summary>不夠。還要確認其他是預期的 409（不是 500），以及 remaining 等於 0。更完整還可以查訂單筆數。</details>

---

## 8. 面試準備

**目標：** 能回答追問，不只背定義。

**比喻：** 面試官像挑剔的客人，每個答案後面都會問「那如果……呢？」

**說明：** 回答順序建議「結論 → 理由 → 例子 → 取捨」。

### 8.1 常見 15 題

**1.【共通】什麼是 API？**
答：程式之間的約定，定義能呼叫什麼、給什麼、拿回什麼，讓呼叫方不依賴實作。
追問：API 和 SDK 差在哪？（SDK 是幫你呼叫 API 的工具包。）

**2.【共通】GET 和 POST 差在哪？**
答：語意不同。GET 讀取，safe 且 idempotent，可被快取；POST 交給伺服器處理，兩者皆非。
追問：POST 比較安全嗎？（不是。body 不在網址上，但沒有 HTTPS 一樣是明文。）

**3.【後端】什麼是冪等？哪些 method 是？**
答：做一次和多次的預期效果相同。GET、PUT、DELETE 依規範是；POST、PATCH 不保證。要靠實作達成。
追問：怎麼讓 POST 可以安全重送？（Idempotency-Key。）

**4.【共通】401 和 403？**
答：401 身分不明或憑證無效；403 身分清楚但沒權限。
追問：什麼時候故意回 404？（不想透露資源是否存在。）

**5.【共通】4xx 和 5xx？**
答：4xx 是請求方的問題，原樣重送通常沒用（429、408 例外）；5xx 是伺服器的問題，可考慮退避重試。
追問：全部回 200 有什麼問題？（監控、快取、重試機制失效。）

**6.【後端】REST 和 GraphQL 怎麼選？**
答：看 client 多樣性、資料形狀與團隊經驗。一般 CRUD 用 REST。
追問：GraphQL 的 N+1 問題是什麼？（每個欄位各查一次資料庫，通常用批次載入解決。）

**7.【後端】PUT 和 PATCH？**
答：PUT 用送出的內容整份取代；PATCH 描述部分修改。
追問：PATCH 冪等嗎？（看內容。「名稱改成 A」是，「庫存加 1」不是。）

**8.【後端】怎麼防超賣？**
答：資料庫條件更新，檢查和扣減同一句，看影響筆數。
追問：多台伺服器還有效嗎？（有效，因為保證在資料庫。）流量極大呢？（同一列變熱點，可考慮排隊、庫存分桶、先在快取預扣，都會增加一致性複雜度。）

**9.【後端】Idempotency-Key 同時到兩個怎麼辦？**
答：用唯一鍵讓資料庫決定誰先。後到的等待後回相同結果，或回 409 處理中。
追問：為什麼不能先查有沒有再寫入？（兩個都查到沒有。）

**10.【後端】認證和授權？token 放哪？**
答：認證確認身分，授權確認權限。API 常用 `Authorization` header。
追問：JWT（自帶簽章資訊的 token 格式）怎麼登出？（發出後在過期前仍有效，需短效期加 refresh token，或維護撤銷清單。）

**11.【後端】分頁怎麼做？**
答：offset 簡單可跳頁；cursor 穩定、深頁快。一定限制每頁上限。
追問：offset 為什麼深頁慢？（資料庫仍要走過前面被略過的列。）

**12.【共通】API 版本怎麼管？**
答：路徑或 header 皆可；盡量只做向後相容的新增，破壞性變更才開新版，並公告停用時程。
追問：什麼算破壞性變更？

**13.【前端】`fetch` 收到 404 會進 `catch` 嗎？**
答：不會。要檢查 `res.ok`。
追問：什麼情況會 reject？（網路失敗、CORS 被擋、被 abort。）

**14.【前端】什麼是 CORS？怎麼解？**
答：瀏覽器限制跨來源讀取回應，由 server 回 header 放行。
追問：什麼是 preflight？能不能在前端關掉 CORS？（不能。開發時可用 proxy。）

**15.【前端】請求逾時了，可以直接重送嗎？**
答：GET 可以。寫入操作不確定是否已成功，要帶同一個 Idempotency-Key，或先查詢結果。
追問：重試間隔怎麼定？（指數退避加 jitter、限次數。）

### 8.2 五分鐘 API 設計口述範例

題目：「請設計一個訂票 API。」

> **（0:00，釐清需求）** 我先確認範圍：看活動、訂票、查訂單、取消，不含金流和選位。看活動不用登入。一次最多 4 張。最重要的限制是不能超賣。
>
> **（0:45，資料）** 兩個主要實體：活動，有總量和剩餘量；訂單，有使用者、活動、張數、狀態。取消只改狀態，紀錄保留。
>
> **（1:30，endpoint）** `GET /v1/events` 加分頁、`GET /v1/events/{id}`、`POST /v1/bookings`、`GET /v1/me/bookings`、`POST /v1/bookings/{id}/cancel`。使用者身分從 token 取，不讓 client 傳 user_id。
>
> **（2:30，錯誤）** 統一用 Problem Details，加機器可讀的 code。驗證失敗 422、沒登入 401、售完 409。別人的訂單回 404。
>
> **（3:15，併發與重送）** 超賣用條件更新。重送用 Idempotency-Key，用唯一鍵處理同時到達，和扣票放同一個 transaction。
>
> **（4:15，取捨與擴充）** 目前用 offset 分頁，資料量大改 cursor。如果加金流，訂單要有 pending 狀態和過期釋放，Idempotency 也要改成記錄處理中。流量大時考慮 rate limit 和排隊。您想深入哪一部分？

### 8.3 常見錯誤回答

| 錯誤說法 | 問題 | 比較好的說法 |
|---|---|---|
| 「REST 就是用 JSON 的 HTTP API」 | REST 不規定 JSON | 「以資源為中心，用 HTTP 語意操作」 |
| 「PUT 一定冪等」 | 實作寫錯就不是 | 「規範要求它冪等，要靠實作達成」 |
| 「POST 比 GET 安全」 | 加密靠 HTTPS | 「敏感資料不放網址，傳輸用 HTTPS」 |
| 「包在 transaction 就不會超賣」 | 看資料庫和隔離等級 | 「用條件更新或明確的鎖」 |
| 「先查餘票夠不夠再扣」 | race condition | 「檢查和扣減要原子化」 |
| 「前端擋掉就好」 | 任何人能直接打 API | 「前端驗證改善體驗，後端驗證才算數」 |
| 「設了 CORS 就安全了」 | 只約束瀏覽器 | 「CORS 不取代認證授權」 |
| 「失敗就一直重試」 | 放大故障、重複寫入 | 「限次數、退避、只重試可安全重送的」 |

**面試怎麼講：** 不確定就直說「我沒實作過，但我會這樣查／這樣驗證」，比編答案好。

**自我檢查：** 不看稿，用 5 分鐘講「設計圖書館借書 API」，錄下來聽一次。有沒有講到併發和錯誤？

---

## 9. 練習

**目標：** 不看範例獨立設計一次。

**比喻：** 看別人煮和自己煮是兩回事。

**說明：** 每題寫出：實體、路徑與 method、錯誤情況、併發與重送怎麼處理。寫完再看解答。

**面試怎麼講：** 先問需求，再開始設計。

**自我檢查：** 每個寫入 endpoint，你能回答「同時兩個請求會怎樣？重送一次會怎樣？」嗎？

### 練習 1（易）：圖書館借還書

查書、借書、還書、查自己的借閱紀錄。每本書可能有多本複本。

### 練習 2（中）：餐廳訂位

指定日期、時段、人數訂位；每時段座位有限；可取消。

### 練習 3（難）：限量優惠券搶購

限量 100 張，每人限領 1 張，瞬間流量很大。

---

## 解答（參考，不是唯一答案；程式與 SQL 未實測）

### 解答 1

- 實體：`books(id, title, total, available)`、`loans(id, user_id, book_id, status, due_at)`
- `GET /v1/books`、`GET /v1/books/{id}`、`POST /v1/loans`、`POST /v1/loans/{id}/return`、`GET /v1/me/loans`
- 借書：`UPDATE books SET available = available - 1 WHERE id = ? AND available >= 1`，影響 0 筆回 409
- 還書：`UPDATE loans SET status = 'returned' WHERE id = ? AND user_id = ? AND status = 'borrowed'`，改到了才把 `available` 加回
- 借書帶 Idempotency-Key

### 解答 2

- 實體：`slots(date, time, capacity_left)`，唯一鍵 `(date, time)`；`reservations(id, user_id, slot_id, party_size, status)`
- `GET /v1/slots?date=2027-03-01&party_size=4`、`POST /v1/reservations`、`GET /v1/me/reservations`、`POST /v1/reservations/{id}/cancel`
- 扣座位：`UPDATE slots SET capacity_left = capacity_left - ? WHERE id = ? AND capacity_left >= ?`
- 追問點：時區要明確（用帶時差的 ISO 8601）；以「桌」為單位比「座位數」複雜，要處理併桌；同一人同時段重複訂位要不要擋

### 解答 3

- 實體：`campaigns(id, remaining)`、`coupons(id, campaign_id, user_id)`，唯一鍵 `(campaign_id, user_id)`
- `POST /v1/campaigns/{id}/claims`、`GET /v1/me/coupons`
- 同一個 transaction 裡：先 `INSERT` 優惠券（唯一鍵擋重複領取），再條件更新 `remaining`；扣不到就整個 rollback
- 「每人限領一張」讓重送天然安全：重複時回已領到的那張或 409
- 大流量：rate limit、售完後用快取快速拒絕、佇列削峰。非同步處理時回 `202 Accepted` 加查詢結果的網址
- 追問點：快取預扣和資料庫不一致怎麼補償
