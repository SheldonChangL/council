# Council Office — Pixel UI 整合計畫

把 LLM Council 從純 CLI 工具升級成「可佈置的俯視 pixel 辦公室」。
參考概念來自 [pixel-agents](https://github.com/pablodelucca/pixel-agents)，但 **不抄程式碼、不用它的 sprite**，所有視覺自製、SVG 程式生成。

---

## 🚦 目前狀態（給未來 session 接手用）

**完成度**：M1 / M1.5 / M2.A / M2.B / M3.A / M3.B / M3.C / M3.D / M3.E **全部完成**。

**未實際跑過真實 council**：使用者尚未實際跑 `council --chamber-only` 驗證端對端是否真的能讓 5 個 advisor + Chairman 在瀏覽器即時動。Smoke test（server/recorder/SSE schema）都通過。

**下次接手要做的**：
1. 跑 `python3.13 council.py --chamber-only` 看實際體驗
2. 如果有 bug → 修
3. 都 OK → 進入 M4 polishing（README、跨平台、--no-chamber 預設行為等）

---

## 🚀 Quick Start（給未來開發或 demo）

```bash
# 三種模式

# A. 純文字模式（既有，不變）
$ python3.13 council.py "要不要做訂閱制？"

# B. CLI 帶議題 + 開瀏覽器看戲
$ python3.13 council.py --chamber "要不要做訂閱制？"

# C. Browser-first：先開瀏覽器，再在瀏覽器內輸議題
$ python3.13 council.py --chamber-only

# 其他
$ python3.13 council.py --list-clis              # 看 claude/gemini/codex 哪個可用
$ python3.13 council.py --timeline-out path.json # 自訂 timeline.json 路徑
$ python3.13 council.py --chamber-port 8888 ...  # 自訂 SSE port
```

跑完後產出：
- `council-report-{ts}.html` — 純文字報告（既有）
- `council-transcript-{ts}.md` — transcript
- `council-timeline-{ts}.json` — Layer 1 events (PROTOCOL v1.1)
- `council-chamber-{ts}.html` — **★ Pixel 動畫離線重播 ★**

---

## 📂 檔案結構

```
council.py                    ← 核心 CLI + SSE Server + TimelineRecorder
chamber/
├── PROTOCOL.md               ← Event 協議 v1.1（council.py ↔ chamber-final.html）
├── characters.js             ← 6 隻角色 SVG generator
├── scene.js                  ← 家具 generator + renderLayout()
├── default-layout.js         ← LAYOUT_DEFAULT（內建辦公室）
├── default-timeline.js       ← TIMELINE_DEFAULT（mock 4-round）
├── chamber-c1.html           ← M1 角色 portrait 對照
├── chamber-c2.html           ← M1 靜態俯視場景
├── chamber-c3.html           ← M1.5 4-round 動畫 (JSON-driven)
├── chamber-m2.html           ← M2.A layout JSON demo
├── chamber-m2b.html          ← M2.B Office Editor
├── chamber-m3d-demo.html     ← M3.D self-contained report 範例
└── chamber-final.html        ★ M3.C: Watch + Edit + SSE + 議題輸入
tasks/
└── todo.md                   ← 這個檔案
```

---

## 已敲定決策（不再變）

| 項目 | 決策 |
|---|---|
| 觀看模式 | Live (SSE) + Replay (HTML) 都做 |
| 角色製作 | 純 SVG 程式生成（零圖檔、零版權風險） |
| 場景視角 | 偽俯視 top-down（地板俯視、角色正面 sprite，RPG 風格） |
| 角色動作 | 完整：站立 idle / 走動 / 指人 / 低頭讀 |
| Layout 存放 | localStorage 為主 + 可匯出/匯入 .json |
| Timeline 協議 | 兩層：Layer 1 (LLM events from council.py) / Layer 2 (animation events for frontend) |
| Chairman 外型 | 採用使用者老闆形象（黑髮側分、淺灰西裝、銀領帶、金領帶夾、抱胸、左腕黑錶）|
| Moderator 文字 | hardcode template，不額外 LLM call |
| R3 counter-attack 配對 | v1 用 round-robin（不解析 LLM 文字） |

---

## Milestones

### [x] M1 — Standalone Chamber Demo — 完成

雙擊即可看的 HTML 三件套：

- [x] **C1** `chamber-c1.html` — 6 隻 SVG 角色 portrait 對照（Chairman 改用老闆形象）
- [x] **C2** `chamber-c2.html` — 俯視辦公室 + 6 角色 idle
- [x] **C3** `chamber-c3.html` — 完整 4-round 戲劇動畫 + 播放控制

### [x] M1.5 — Timeline JSON 化 — 完成

把 hardcode timeline 抽成可外部餵入的 JSON。

- [x] `chamber/default-timeline.js`（TIMELINE_DEFAULT）
- [x] chamber-c3.html 從 JSON 載入而非 hardcode

### [x] M2.A — Layout JSON + 場景 renderer 抽出 — 完成

- [x] `chamber/scene.js`（家具 generator + `renderLayout()`）
- [x] `chamber/default-layout.js`（LAYOUT_DEFAULT）
- [x] `chamber-m2.html`（純 layout-driven demo）

### [x] M2.B — Office Editor — 完成

- [x] 三欄式 UI（家具庫 / 場景 / 屬性面板）
- [x] 11 種家具 catalog（含 lamp / poster / carpet）
- [x] 拖放 + snap 16px + 邊界 clamp
- [x] 旋轉 / 複製 / 刪除 / 指派 advisor
- [x] Undo/Redo (50 步)、localStorage、匯入匯出 JSON
- [x] 鍵盤快捷鍵（Cmd+Z/Y / Delete / D / R / Esc）

### [x] PROTOCOL v1.1 — Event 協議定稿

含 `chairman-moderate` event（intro / r1-to-r2 / r2-to-r3 / r3-to-r4）

### [x] M3.A — council.py Timeline Recorder — 完成

- [x] ADVISORS 加 `id` 欄位
- [x] `MODERATOR_LINES` 字典 + `TimelineRecorder` class
- [x] `run_council` 內 emit 全部 events（PROTOCOL v1.1）
- [x] CLI flag `--timeline-out PATH`

### [x] M3.B — SSE Server — 完成

- [x] `ChamberServer` class（stdlib `http.server` + threading）
- [x] `TimelineRecorder.emit()` 接 `chamber_server.push()`
- [x] CLI flags `--chamber` / `--chamber-only` / `--chamber-port N`
- [x] Smoke test 通過（push event → SSE stream → client 收到）

### [x] M3.C — chamber-final.html — 完成

- [x] Tab UI（Watch / Edit Office）
- [x] 議題輸入框 + 🚀 Send
- [x] 載入 timeline.json file selector（offline replay）
- [x] EventSource SSE client
- [x] 兩 tab 共用 LAYOUT（localStorage）

### [x] M3.D — Self-contained Chamber Report — 完成

- [x] `build_chamber_timeline_layer2(recorder)` Layer 1→2 translator (Python)
- [x] `generate_chamber_report(layer2, ts)` inline 整份 chamber 到 HTML
- [x] `run_council` 結尾自動產 `council-chamber-{ts}.html`
- [x] 預設用瀏覽器開 chamber report

### [x] M3.E — chamber-final.html Layer 1→2 Translator — 完成

- [x] `buildLayer2FromCollectedEvents(layer1Events)` 累積式翻譯
- [x] `refreshTimelineKeepPlayhead()` 動畫不重啟
- [x] `handleSseEvent()` 接 SSE + 自動切回 Watch tab + 自動播放

---

## 🔜 待做

### [ ] **驗證**（使用者下次來時要做）

- [ ] 跑 `python3.13 council.py --chamber-only`，瀏覽器輸入議題、按 Send
- [ ] 看 5 advisor + chairman 是否如期演出 4 round
- [ ] 試 `python3.13 council.py --chamber "問題"`（CLI-first 模式）
- [ ] 確認結束後 `council-chamber-{ts}.html` 離線可重播
- [ ] 試 chamber-final.html 的 Edit Office tab，佈置後切回 Watch 看角色站對位置

### [ ] M4 — Polishing（驗證通過後）

- [ ] `--no-chamber` flag（強制純文字模式，預設行為討論）
- [ ] README 加 Chamber 段落 + 截圖 + Quick Start
- [ ] 跨平台確認（macOS ✓ / Linux / Windows — SSE 可能要驗）
- [ ] 失敗 / 復原 視覺更明顯（目前用 CSS filter，可考慮加 SVG 浮動圖示）
- [ ] `--show-layout` flag（印出目前 localStorage layout 摘要）
- [ ] Server 端 SSE keepalive 改善（目前每 0.5s 一個 ping）
- [ ] 議題顯示在後牆白板（目前白板寫死 "COUNCIL?"）

### [ ] M5 — v2 進階（未來，可選）

- [ ] R3 counter-attack target 從 LLM rebuttal text 語意解析（取代 round-robin）
- [ ] 議題即時 streaming（advisor 邊講邊出 bubble，typewriter 效果）
- [ ] Moderator text 改由 chairman LLM 動態生成（更自然，多花 4 個 call）
- [ ] 多場 session 並行
- [ ] 把 chamber-c1/c2/c3/m2/m2b 收進歷史目錄，主入口只剩 chamber-final.html
- [ ] 把場景渲染抽到 `chamber-runtime.js` 真正模組化
- [ ] Council 內議題語言切換（目前 auto-detect by CJK ratio）

---

## 風險與緩解

| 風險 | 緩解 |
|---|---|
| SVG 程式生成 6 隻角色辨識度不足 | C1 portrait 驗收通過 ✓ |
| 編輯器 UX 太複雜 | M2.B 完成、Cmd+Z/Y 快捷鍵 |
| 4-round timeline 不夠戲劇 | 加入 chairman-moderate 串場 ✓ |
| SSE 在 Windows stdlib 問題 | 待 M4 跨平台驗證；可考慮 long-polling fallback |
| 動畫播放速度 vs LLM 實際時長不一致 | PROTOCOL v1.1 策略 B：推進到 idle 等候（已實作）|
| LLM bubble 文字過長 | translator 內 `trim(text, 120)` 處理 |

---

## Review 區

### M1 Review（C1+C2+C3 完成）

**達成**：6 隻 SVG 角色辨識度高、Chairman 改成老闆形象、4-round 動畫完整。
**意外發現**：「偽俯視」（角色仍正面、地板俯視）比真 90° 俯視看起來更好。
**沒做**：4 方向 walking sprites（用 idle 擺動代替，CSS animation 即可）。

### M2 Review

**達成**：拖放 / 旋轉 / 指派 advisor / Undo / Redo / localStorage 全部可用。家具庫 11 種，足夠 demo。
**經驗**：用 `data-id` 在 SVG element 上做識別最簡單。snap 16px 體感剛好。
**沒做**：Group select / multi-select / 對齊輔助線。

### M3 Review（A+B+C+D+E 完成）

**達成**：
- 兩層 event protocol（Layer 1 LLM events / Layer 2 animation events）成功解耦 LLM 真實時長 vs 動畫節奏
- council.py 加 SSE server 後行為向後相容（不加 `--chamber` 走純文字模式）
- `build_chamber_timeline_layer2` 在 Python 跟 JS 兩邊各寫一份，schema 一致

**意外發現**：
- SSE keep-alive 在 BaseHTTPRequestHandler 用 sleep + ping 比較穩定
- Edit tab 跟 Watch tab 共用同一個 SVG element（用 appendChild 搬家）比兩個 SVG 同步資料更簡單

**沒做**：
- 實際跑一場真實 LLM debate 驗證（使用者要求先記錄狀況，等等問）
- chamber-final.html UI 還沒大量 polish

### M4 Review
_(尚未開始)_

### M5 Review
_(尚未開始)_

---

## 📝 對話脈絡（給未來 session 接手用）

- 使用者：sheldon.chang，老闆是「PRESTIGE 40 under 40」獎得主，黑髮側分、淺灰西裝。Chairman 形象採用他。
- council.py 是使用者既有專案：基於 Andrej Karpathy LLM Council 方法、Python CLI 工具、用 claude/gemini/codex 三個 CLI 跑 4-round debate。
- 本次任務起點：使用者看到 pablodelucca/pixel-agents repo 想套類似 UI 但要避免版權 + 想加「自己佈置辦公室」功能。
- 決策過程：在多次互動中逐步收斂方向（C1→C3 拆 checkpoint / 抽 JSON layer / 加 chairman-moderate event 等）。
- 使用者偏好：精簡溝通、繁體中文回應、不要過度 over-engineer、Plan First / Verify Plan / Capture Lessons（見 ~/.claude/CLAUDE.md）。
