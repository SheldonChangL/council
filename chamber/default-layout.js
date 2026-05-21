// ═══════════════════════════════════════════════════════════════════════
// Council Office — Default Layout
//
// 結構：
//   { version, meta, tileSize, viewBox, background, furniture }
//
// 每個 furniture item:
//   id: 唯一識別（給 editor 用）
//   type: 對應 FURNITURE_RENDERERS key
//   x, y: SVG 座標
//   rotation: 0 / 90 / 180 / 270 （選填）
//   assignedTo: 指派給哪個 advisor id（只對 desk 有意義）
// ═══════════════════════════════════════════════════════════════════════

const LAYOUT_DEFAULT = {
  version: 1,

  meta: {
    name: 'Default Office',
    description: '5 個 advisor 一字排開、Chairman 後方中央',
    author: 'system',
  },

  tileSize: 32,
  viewBox: [0, 0, 768, 480],

  background: {
    floor: 'wood-plank',  // 'wood-plank' | 'tile' | 'carpet'
    walls: 'brick',       // 'brick' | 'concrete'
  },

  furniture: [
    // ── 後牆白板 ──
    { id: 'whiteboard-1', type: 'whiteboard', x: 224, y: 32 },

    // ── 左牆書櫃 ──
    { id: 'bookshelf-1', type: 'bookshelf', x: 32, y: 192 },

    // ── 右牆植物 ──
    { id: 'plant-1', type: 'plant', x: 704, y: 224 },
    { id: 'plant-2', type: 'plant', x: 704, y: 384 },

    // ── Chairman 區 ──
    { id: 'chairman-desk-1',  type: 'chairman-desk',  x: 288, y: 128 },
    { id: 'chairman-chair-1', type: 'chairman-chair', x: 352, y: 184 },

    // ── 5 個 advisor 桌（指派給 5 位 advisor）──
    { id: 'desk-1', type: 'desk', x:  80, y: 296, assignedTo: 'contrarian' },
    { id: 'desk-2', type: 'desk', x: 176, y: 296, assignedTo: 'first-principles' },
    { id: 'desk-3', type: 'desk', x: 304, y: 296, assignedTo: 'expansionist' },
    { id: 'desk-4', type: 'desk', x: 432, y: 296, assignedTo: 'outsider' },
    { id: 'desk-5', type: 'desk', x: 560, y: 296, assignedTo: 'executor' },

    // ── 5 個 advisor 椅 ──
    { id: 'chair-1', type: 'chair', x: 104, y: 336 },
    { id: 'chair-2', type: 'chair', x: 200, y: 336 },
    { id: 'chair-3', type: 'chair', x: 328, y: 336 },
    { id: 'chair-4', type: 'chair', x: 456, y: 336 },
    { id: 'chair-5', type: 'chair', x: 584, y: 336 },

    // ── 右下咖啡機 ──
    { id: 'coffee-1', type: 'coffee', x: 640, y: 416 },
  ],
};
