# API 入門與面試準備

用繁體中文寫的 API 教程，附一個一步步做出來的訂票系統（Python 3.12、FastAPI、SQLite、uv）。

**適合：** 後端新鮮人與轉職者（會基本 Python）、前端求職者（會基本 JavaScript）。

👉 **從 [tutorial.md](tutorial.md) 開始讀。**

## 內容

1. 什麼是 API
2. HTTP 基礎
3. API 風格
4. 設計 REST API
5. 從零實作訂票系統
6. 前端怎麼串
7. 測試與 API 文件
8. 面試準備（15 題、五分鐘口述範例、常見錯誤回答）
9. 練習（3 題，附參考解答）

## 範例的六個階段

每個資料夾都能單獨執行。

| 資料夾 | 主題 |
|---|---|
| `stages/s0_minimal` | 最小版 |
| `stages/s1_database` | 接上資料庫 |
| `stages/s2_validation` | 輸入驗證與錯誤格式 |
| `stages/s3_auth` | 認證與授權 |
| `stages/s4_idempotency` | Idempotency-Key |
| `stages/s5_oversell` | 防超賣（最終版） |

另有 `frontend/index.html`（前端串接）、`race.py`（同時送 10 個訂票請求）、`tests/`（pytest）。

## 快速開始

需要先安裝 [uv](https://docs.astral.sh/uv/)。以下指令在專案根目錄用 PowerShell 執行。

```powershell
uv sync
```

啟動最終版 API，互動文件在 <http://127.0.0.1:8000/docs>：

```powershell
uv run uvicorn main:app --app-dir stages\s5_oversell
```

另開一個視窗啟動前端，再打開 <http://127.0.0.1:5500>：

```powershell
uv run python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

API 啟動中時，可以試併發搶票：

```powershell
uv run python race.py
```

跑測試（不用先啟動 API）：

```powershell
uv run pytest
```

## 注意

- **僅供教學。** 認證用寫死在原始碼裡的固定 token，正式環境不能這樣做。
- `s0`～`s4` 是教學用的中間版本，缺少後面階段才補上的防護（`s3`、`s4` 另有示範用延遲）。完成版是 `s5_oversell`。
- 教程裡標「未實測」的內容沒有實際執行過；練習的參考解答也未實測。
