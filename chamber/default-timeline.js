// ═══════════════════════════════════════════════════════════════════════
// Council Office — Default Timeline (28 秒 mock 4-round debate)
//
// 結構：
//   { version, meta, duration, rounds, actors, events }
//
// 未來 council.py 接上後，會 emit 一份相同 schema 的 JSON，
// chamber-c3.html 不需修改即可播放。
//
// Event types:
//   speak       params: { text }
//   speak-big   params: { text }  ← Chairman verdict
//   walk        params: { tx, ty }
//   read        params: {}
//   point       params: { toActor, text }
//   listen      params: {}
//   (未來可加 applause / fail / recover ...)
// ═══════════════════════════════════════════════════════════════════════

const TIMELINE_DEFAULT = {
  version: 1,

  meta: {
    question: '範例問題：要不要把產品改成訂閱制？',
    generated_at: '2026-05-19T10:00:00',
    language: 'zh',
    source: 'mock',
  },

  duration: 28,

  rounds: [
    { id: 'r1', name: 'R1 · Advisors 並行發言',    start: 0,  end: 6,  color: '#4f46e5' },
    { id: 'r2', name: 'R2 · 互換桌位 Peer Review', start: 6,  end: 13, color: '#0891b2' },
    { id: 'r3', name: 'R3 · Rebuttal 互相反駁',     start: 13, end: 20, color: '#dc2626' },
    { id: 'r4', name: 'R4 · Chairman 宣判',         start: 20, end: 28, color: '#d4a017' },
  ],

  actors: [
    { id: 'contrarian',       type: 'advisor',  name: 'The Contrarian',           spawn: { x:  96, y: 352 } },
    { id: 'first-principles', type: 'advisor',  name: 'First Principles Thinker', spawn: { x: 192, y: 352 } },
    { id: 'expansionist',     type: 'advisor',  name: 'The Expansionist',         spawn: { x: 320, y: 352 } },
    { id: 'outsider',         type: 'advisor',  name: 'The Outsider',             spawn: { x: 448, y: 352 } },
    { id: 'executor',         type: 'advisor',  name: 'The Executor',             spawn: { x: 576, y: 352 } },
    { id: 'chairman',         type: 'chairman', name: 'Chairman',                 spawn: { x: 352, y: 192 } },
  ],

  events: [
    // ── R1 (0.2 - 5s): 5 advisor 並行發言 ──
    { actor: 'contrarian',       t: 0.2, dur: 4.8, type: 'speak', params: { text: '前提就站不住腳' } },
    { actor: 'first-principles', t: 0.2, dur: 4.8, type: 'speak', params: { text: '真正要解的是什麼？' } },
    { actor: 'expansionist',     t: 0.2, dur: 4.8, type: 'speak', params: { text: '上行空間被低估' } },
    { actor: 'outsider',         t: 0.2, dur: 4.8, type: 'speak', params: { text: '對外人完全 confusing' } },
    { actor: 'executor',         t: 0.2, dur: 4.8, type: 'speak', params: { text: '週一你動什麼？' } },

    // ── R2 (6 - 12s): 走到下一位桌前 → 讀 → 走回 ──
    // contrarian → first-principles
    { actor: 'contrarian',       t: 6,    dur: 1.5, type: 'walk', params: { tx: 200, ty: 344 } },
    { actor: 'contrarian',       t: 7.5,  dur: 3,   type: 'read', params: {} },
    { actor: 'contrarian',       t: 10.5, dur: 1.5, type: 'walk', params: { tx:  96, ty: 352 } },
    // first-principles → expansionist
    { actor: 'first-principles', t: 6,    dur: 1.5, type: 'walk', params: { tx: 328, ty: 344 } },
    { actor: 'first-principles', t: 7.5,  dur: 3,   type: 'read', params: {} },
    { actor: 'first-principles', t: 10.5, dur: 1.5, type: 'walk', params: { tx: 192, ty: 352 } },
    // expansionist → outsider
    { actor: 'expansionist',     t: 6,    dur: 1.5, type: 'walk', params: { tx: 456, ty: 344 } },
    { actor: 'expansionist',     t: 7.5,  dur: 3,   type: 'read', params: {} },
    { actor: 'expansionist',     t: 10.5, dur: 1.5, type: 'walk', params: { tx: 320, ty: 352 } },
    // outsider → executor
    { actor: 'outsider',         t: 6,    dur: 1.5, type: 'walk', params: { tx: 584, ty: 344 } },
    { actor: 'outsider',         t: 7.5,  dur: 3,   type: 'read', params: {} },
    { actor: 'outsider',         t: 10.5, dur: 1.5, type: 'walk', params: { tx: 448, ty: 352 } },
    // executor → contrarian
    { actor: 'executor',         t: 6,    dur: 1.5, type: 'walk', params: { tx: 104, ty: 344 } },
    { actor: 'executor',         t: 7.5,  dur: 3,   type: 'read', params: {} },
    { actor: 'executor',         t: 10.5, dur: 1.5, type: 'walk', params: { tx: 576, ty: 352 } },

    // ── R3 (13 - 19.5s): 走到 counter-attack target → 指人 + 罵話 → 走回 ──
    // contrarian → expansionist
    { actor: 'contrarian',       t: 13,   dur: 1.5, type: 'walk',  params: { tx: 264, ty: 352 } },
    { actor: 'contrarian',       t: 14.5, dur: 3.5, type: 'point', params: { toActor: 'expansionist', text: '你忽略了反面' } },
    { actor: 'contrarian',       t: 18,   dur: 1.5, type: 'walk',  params: { tx:  96, ty: 352 } },
    // first-principles → outsider
    { actor: 'first-principles', t: 13,   dur: 1.5, type: 'walk',  params: { tx: 392, ty: 352 } },
    { actor: 'first-principles', t: 14.5, dur: 3.5, type: 'point', params: { toActor: 'outsider', text: 'framework 站不住' } },
    { actor: 'first-principles', t: 18,   dur: 1.5, type: 'walk',  params: { tx: 192, ty: 352 } },
    // expansionist → executor
    { actor: 'expansionist',     t: 13,   dur: 1.5, type: 'walk',  params: { tx: 520, ty: 352 } },
    { actor: 'expansionist',     t: 14.5, dur: 3.5, type: 'point', params: { toActor: 'executor', text: '你太保守了' } },
    { actor: 'expansionist',     t: 18,   dur: 1.5, type: 'walk',  params: { tx: 320, ty: 352 } },
    // outsider → contrarian
    { actor: 'outsider',         t: 13,   dur: 1.5, type: 'walk',  params: { tx: 152, ty: 352 } },
    { actor: 'outsider',         t: 14.5, dur: 3.5, type: 'point', params: { toActor: 'contrarian', text: '聽不懂你說什麼' } },
    { actor: 'outsider',         t: 18,   dur: 1.5, type: 'walk',  params: { tx: 448, ty: 352 } },
    // executor → first-principles
    { actor: 'executor',         t: 13,   dur: 1.5, type: 'walk',  params: { tx: 248, ty: 352 } },
    { actor: 'executor',         t: 14.5, dur: 3.5, type: 'point', params: { toActor: 'first-principles', text: '想法很好但做不到' } },
    { actor: 'executor',         t: 18,   dur: 1.5, type: 'walk',  params: { tx: 576, ty: 352 } },

    // ── R4 (20 - 28s): 圍到 chairman 大桌前 → chairman 宣判 ──
    { actor: 'contrarian',       t: 20, dur: 2, type: 'walk',   params: { tx: 200, ty: 232 } },
    { actor: 'first-principles', t: 20, dur: 2, type: 'walk',   params: { tx: 264, ty: 232 } },
    { actor: 'expansionist',     t: 20, dur: 2, type: 'walk',   params: { tx: 384, ty: 248 } },
    { actor: 'outsider',         t: 20, dur: 2, type: 'walk',   params: { tx: 448, ty: 232 } },
    { actor: 'executor',         t: 20, dur: 2, type: 'walk',   params: { tx: 512, ty: 232 } },

    { actor: 'contrarian',       t: 22, dur: 6, type: 'listen', params: {} },
    { actor: 'first-principles', t: 22, dur: 6, type: 'listen', params: {} },
    { actor: 'expansionist',     t: 22, dur: 6, type: 'listen', params: {} },
    { actor: 'outsider',         t: 22, dur: 6, type: 'listen', params: {} },
    { actor: 'executor',         t: 22, dur: 6, type: 'listen', params: {} },

    {
      actor: 'chairman', t: 22, dur: 6, type: 'speak-big',
      params: {
        text: 'Verdict — Outsider 指出的溝通成本是真正瓶頸；建議從最小可驗證版本開始，週一就動 First Principles 提的核心。',
      },
    },
  ],
};
