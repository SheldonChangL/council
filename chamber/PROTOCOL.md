# Council Chamber SSE Event Protocol v1.1

council.py 與 chamber-final.html 之間的事件協議。

## 架構：兩層設計

```
┌─────────── council.py ──────────┐         ┌──────── chamber-final.html ────────┐
│                                  │         │                                     │
│ Layer 1: LLM Events (這份文件)  │ ──SSE──►│  Layer 2: Animation Events (前端衍生)│
│                                  │         │                                     │
│ 描述「LLM 真實發生了什麼」      │         │ 翻譯成「動畫該演什麼」              │
│ - session-start                  │         │ → timeline.events 推進              │
│ - round-start / round-end        │         │ → speak / walk / point / fail ...   │
│ - advisor-call-start / complete  │         │                                     │
│ - verdict-complete               │         │ 動畫節奏由前端決定，與 LLM 真實    │
│ - session-end / error            │         │ 時長解耦                            │
└──────────────────────────────────┘         └─────────────────────────────────────┘
```

**為什麼分兩層？**

- LLM 完成時間不固定（5~30 秒）；動畫節奏應該穩定
- 動畫風格（時長、轉場）是 UI 決策，不該綁死後端
- 後端只說「事實」，前端決定「怎麼演」

---

## Connection

```http
GET http://localhost:7878/events HTTP/1.1
Accept: text/event-stream
```

每個 event 用標準 SSE 格式：

```
event: <event-type>
data: <JSON payload>

```

## Layer 1 Event Types

所有 event 的 payload 都含 `type` 與 `wall_clock` (Unix epoch float)。

### `session-start`

整場 council 開始時 emit。

```json
{
  "type": "session-start",
  "session_id": "20260519-103000",
  "question": "要不要把產品改成訂閱制？",
  "language": "zh",
  "advisors": [
    { "id": "contrarian",       "name": "The Contrarian",           "primary_cli": "claude" },
    { "id": "first-principles", "name": "First Principles Thinker", "primary_cli": "gemini" },
    { "id": "expansionist",     "name": "The Expansionist",         "primary_cli": "codex" },
    { "id": "outsider",         "name": "The Outsider",             "primary_cli": "gemini" },
    { "id": "executor",         "name": "The Executor",             "primary_cli": "claude" }
  ],
  "chairman": { "primary_cli": "claude" },
  "wall_clock": 1716100000.0
}
```

**前端動作**：
- 重設 timeline events list
- 角色回到 spawn 位置
- 顯示議題於後牆白板

---

### `round-start`

每個 round 開始時 emit。

```json
{
  "type": "round-start",
  "round": 1,
  "name": "Advisors",
  "wall_clock": 1716100001.0
}
```

`round` 值：`1` = Advisors / `2` = Peer Review / `3` = Rebuttal / `4` = Chairman Verdict

**前端動作**：
- round 1：等 advisor-call-complete 來
- round 2-4：預先 schedule 動畫（見「動畫時間軸」）

---

### `advisor-call-start`

特定 advisor 的 LLM call 開始時 emit。

```json
{
  "type": "advisor-call-start",
  "actor": "contrarian",
  "round": 1,
  "primary_cli": "claude",
  "wall_clock": 1716100001.5
}
```

**前端動作**：
- 角色頭頂出現 `...` （思考中指示）

---

### `advisor-call-complete`

特定 advisor 完成（成功 / 復原 / 失敗）。

**成功**：
```json
{
  "type": "advisor-call-complete",
  "actor": "contrarian",
  "round": 1,
  "duration_sec": 8.3,
  "status": "success",
  "used_cli": "claude",
  "text": "前提就站不住腳……",
  "attempts": [{ "cli": "claude", "attempt": 1, "ok": true }],
  "wall_clock": 1716100009.8
}
```

**復原（primary 失敗、fallback 救回）**：
```json
{
  "type": "advisor-call-complete",
  "actor": "contrarian",
  "round": 1,
  "duration_sec": 12.5,
  "status": "recovered",
  "used_cli": "gemini",
  "text": "前提就站不住腳……",
  "attempts": [
    { "cli": "claude", "attempt": 1, "ok": false, "error": "empty stdout" },
    { "cli": "claude", "attempt": 2, "ok": false, "error": "empty stdout" },
    { "cli": "gemini", "attempt": 1, "ok": true }
  ],
  "wall_clock": 1716100014.0
}
```

**失敗（全部 CLI 都失敗）**：
```json
{
  "type": "advisor-call-complete",
  "actor": "expansionist",
  "round": 1,
  "duration_sec": 4.2,
  "status": "failed",
  "used_cli": null,
  "text": "[ALL CLIs FAILED]\nclaude: ...\ngemini: ...",
  "attempts": [...],
  "wall_clock": 1716100005.7
}
```

**前端動作**：

| status      | 動畫                                          |
|-------------|-----------------------------------------------|
| `success`   | speak bubble（內容 = text）                    |
| `recovered` | speak bubble + 角色頭頂閃黃光 1 秒             |
| `failed`    | 角色變灰 + 頭上 `Z`，bubble 顯示 `[CLI 失敗]` |

---

### `round-end`

```json
{
  "type": "round-end",
  "round": 1,
  "wall_clock": 1716100020.0
}
```

**前端動作**：
- Round 1 end → 等 chairman-moderate 或 round-start
- Round 4 end → 等 session-end

---

### `chairman-moderate` ★ v1.1 新增

Chairman 在 round 之間插話、承上啟下，串接動畫流暢度。

```json
{
  "type": "chairman-moderate",
  "phase": "r1-to-r2",
  "text": "謝謝各位的發言。現在請走到別人桌前，看看不同角度。",
  "duration_hint_sec": 2.5,
  "wall_clock": 1716100020.5
}
```

`phase` 值（4 種預設位置 + 額外彈性）：
- `"intro"`         — session 開始、R1 之前（可選）
- `"r1-to-r2"`      — R1 結束、R2 開始之前
- `"r2-to-r3"`      — R2 結束、R3 開始之前
- `"r3-to-r4"`      — R3 結束、R4 Chairman 自己宣判之前（短一點，過場用）
- `"custom"`        — 開放未來自由插入（如某 advisor 失敗時 chairman 安撫）

`duration_hint_sec` 是 chairman 講話的目標時長（前端可依此計算 bubble 停留時間）。

**前端動作**：
- Chairman 從原位**走到場景中央前方**（如 x=320, y=240）
- 浮出 mid-size bubble（比 advisor 大、比 verdict 小）
- 停留 `duration_hint_sec` 秒
- 走回 Chairman 桌

**為什麼需要這個 event**：
- 沒有 moderate：R1 → R2 期間 5 個 advisor 突然全部起身走動，視覺上像被遙控
- 有 moderate：「Chairman 喊一聲，advisors 才動」，符合會議室直覺

**council.py 端的實作**：
- 不額外呼叫 LLM；用 hardcode template 字串（依議題語言切換）
- 範例：
  ```python
  MODERATOR_LINES = {
      'zh': {
          'intro':     '今天的議題：「{question}」。請各位顧問依序發言。',
          'r1-to-r2':  '謝謝各位的發言。現在請走到別人桌前，看看不同角度。',
          'r2-to-r3':  '讀完別人意見了？現在進入反駁環節 — 誰要先質疑？',
          'r3-to-r4':  '夠了，火藥味十足。讓我整理一下大家的觀點。',
      },
      'en': {
          'intro':     "Today's question: \"{question}\". Advisors, please proceed.",
          'r1-to-r2':  'Thank you, advisors. Now please review each other.',
          'r2-to-r3':  "Read everyone's argument? Open the floor for rebuttals.",
          'r3-to-r4':  'Enough fireworks. Let me synthesize.',
      },
  }
  ```

---

### `verdict-complete`

Chairman 完成宣判。

```json
{
  "type": "verdict-complete",
  "duration_sec": 18.0,
  "status": "success",
  "used_cli": "claude",
  "text": "## Where the Council Agrees\n...\n## The Recommendation\n...",
  "attempts": [...],
  "wall_clock": 1716100078.0
}
```

**前端動作**：
- Chairman 大 bubble（speak-big）顯示 verdict
- 文字較長時自動換行 + 可滑動

---

### `session-end`

```json
{
  "type": "session-end",
  "session_id": "20260519-103000",
  "total_duration_sec": 85.4,
  "stats": {
    "total_calls": 16,
    "success": 14,
    "recovered": 1,
    "failed": 1
  },
  "report_path": "/path/to/chamber-report-20260519-103000.html",
  "transcript_path": "/path/to/council-transcript-20260519-103000.md",
  "wall_clock": 1716100085.4
}
```

**前端動作**：
- 動畫播放完畢
- 顯示「✅ 完成」+ 提供下載報告連結
- SSE 連線可關閉

---

### `error`

致命錯誤（例如沒 CLI、無法啟動 server）。

```json
{
  "type": "error",
  "message": "No CLIs detected. Please install claude, gemini, or codex.",
  "fatal": true,
  "wall_clock": 1716100000.0
}
```

**前端動作**：
- 顯示 error toast / dialog
- 中斷動畫

---

## Layer 2: 前端動畫時間軸

前端維持一個 `ANIM_TIME` 變數（從 session-start 起的秒數），不等於 wall clock。動畫節奏穩定，與 LLM 真實時長解耦。

### Animation slot 表（v1.1 含 chairman-moderate）

| 階段                 | ANIM_TIME      | 動畫內容                                                |
|----------------------|----------------|---------------------------------------------------------|
| (Optional intro)     | 0.0 ~ 2.5      | Chairman 走到中央、開場白                                |
| **Round 1**          | 0.2 / 3.0 ~ 8.0 | 5 個 advisor 並行 speak（4.8s）                          |
| moderate `r1-to-r2`  | 8.5 ~ 11.0     | Chairman 起立、走到中央、insert 一句、走回                 |
| **Round 2**          | 11.5 ~ 17.5    | walk(1.5s) → read(3s) → walk back(1.5s)                  |
| moderate `r2-to-r3`  | 18.0 ~ 20.5    | Chairman 中間插話                                         |
| **Round 3**          | 21.0 ~ 27.0    | walk(1.5s) → point + speak(3s) → walk back(1.5s)          |
| moderate `r3-to-r4`  | 27.5 ~ 29.5    | Chairman 簡短承接                                         |
| **Round 4 Verdict**  | 30.0 ~ 38.0    | 全員 walk to ring(2s) → chairman speak-big(6s)            |
| **Total v1.1**       | **~38s**       | (v1 為 28s，加入 moderate 後總長增加)                     |

### 衍生規則（v1.1）

1. `session-start` → 重設 timeline
2. `chairman-moderate (phase='intro')` 收到 → 推 `chairman-moderate-anim` event (5s)
3. `round-start (round=1)` → 不做事；等 advisor-call-complete
4. `advisor-call-complete (round=1)` → push:
   ```js
   // ANIM_BASE_R1 = intro 結束時間 or 0.2
   { actor, t: ANIM_BASE_R1 + 0.2, dur: 4.8, type: 'speak', text, status }
   ```
5. `chairman-moderate (phase='r1-to-r2')` → push chairman 走到中央 + bubble + 走回（2.5s）
6. `round-start (round=2)` → 對所有成功 advisor 推 R2 動畫
7. `chairman-moderate (phase='r2-to-r3')` → 同上
8. `round-start (round=3)` → 對所有成功 advisor 推 R3 動畫
9. `chairman-moderate (phase='r3-to-r4')` → 短版本（過場感）
10. `verdict-complete` → push chairman speak-big event
11. `session-end` → 等動畫播完顯示「✅ 完成」

### 動畫節奏 vs LLM 節奏不對齊時

- LLM 比動畫快（5 秒就跑完）：動畫照節奏播，多餘的 LLM 結果 buffer 等待
- LLM 比動畫慢（30 秒才完）：動畫播到 idle 等候，收到下個 event 才繼續

**chairman-moderate 的好處**：給 LLM **更多時間 buffer** 在 round 之間運算，動畫不卡

### Counter-attack target 解析（v1 vs v2）

- v1: round-robin（同 default-timeline.js 的 `REBUTTAL_TARGET = [2,3,4,0,1]`）
- v2: 從 rebuttal text 中 mention 的 advisor 名字解析

### 真實時長 vs 動畫時長

LLM 真實跑 30 秒，動畫 28 秒就播完。Round 2 還沒收到 round-start 時：
- **策略 A（同步等）**：動畫播到 5.5s 就暫停，等收到 round-start
- **策略 B（推進）**：直接播完 5 秒 bubble，bubble 淡出後 idle，直到收到 round-start
- **策略 C（mock 補位）**：用 mock 動畫填充，收到真實 event 後對齊

**v1 採策略 B**（最簡單，視覺最不突兀）。

---

## Session 範例（時間線，v1.1 含 moderate）

```
T=0.0    [SSE 連線建立]
T=0.0    council.py emit session-start
T=0.1    council.py emit chairman-moderate (phase=intro)
         前端：Chairman 走到中央 bubble 開場白（議題顯示）
T=2.6    council.py emit round-start (round=1)
T=2.6    council.py emit advisor-call-start × 5（並行）
         前端：5 個角色頭頂出現 "..."
T=4.9    council.py emit advisor-call-complete (contrarian, success)
         前端：push speak event 對應動畫位置
T=8.1    council.py emit advisor-call-complete (executor, success)
T=11.3   council.py emit advisor-call-complete (first-principles, success)
T=14.6   council.py emit advisor-call-complete (outsider, success)
T=17.1   council.py emit advisor-call-complete (expansionist, recovered via gemini)
         前端：expansionist 頭頂閃黃光
T=17.2   council.py emit round-end (round=1)
T=17.3   council.py emit chairman-moderate (phase=r1-to-r2)
         前端：Chairman 走中央 bubble "謝謝各位...走到別人桌前"
T=19.8   council.py emit round-start (round=2)
         前端：5 個 advisor walk → read → walk back
T=19.8   council.py emit advisor-call-start × 5（peer review）
...
T=42.0   council.py emit chairman-moderate (phase=r3-to-r4)
         前端：Chairman 簡短承接「夠了，讓我整理」
T=44.0   council.py emit round-start (round=4)
T=58.0   council.py emit verdict-complete
         前端：Chairman 大 bubble 宣判
T=85.0   council.py emit session-end
         前端：「✅ 完成」+ 下載報告連結
```

---

## v1.1 範圍

✅ 含在 v1.1：
- 9 個 event types（含 `chairman-moderate` ★）
- 4 round 動畫 + 3 個 moderate 插話
- success / recovered / failed 三種視覺
- intro phase（可選）：開場顯示議題
- v1 R3 target 用 round-robin（不解析文字）
- 動畫策略 B（推進到 idle 等候）
- council.py 用 hardcode template 產 moderator text，不額外呼叫 LLM

⏸️ v2 之後：
- R3 從 LLM 文字解析 counter-attack target（語意 mention 解析）
- moderator text 改由 LLM 動態生成（更自然，但增加成本）
- 即時打字機效果（incremental speak）
- 動畫策略 C（mock 補位）
- 暫停 / 跳到某 round
- 多場 session 平行
