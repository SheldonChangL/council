// ═══════════════════════════════════════════════════════════════════════
// Council Office — Scene Renderer
// 從 layout JSON 動態渲染地板 / 牆 / 家具
//
// 共用於 chamber-m2 / chamber-m3-editor / chamber-final
// 依賴 characters.js 提供的 svgEl / block / NS / PX
// ═══════════════════════════════════════════════════════════════════════

const TILE = 32;
const OFFICE_W = 24;
const OFFICE_H = 15;

function sceneRect(parent, x, y, w, h, fill) {
  parent.appendChild(svgEl('rect', { x, y, width: w, height: h, fill }));
}


// ═══════════════════════════════════════════════════════════════════════
// 地板 patterns
// ═══════════════════════════════════════════════════════════════════════

function renderFloorWood(parent) {
  const g = svgEl('g', { class: 'floor' });
  sceneRect(g, 0, 0, OFFICE_W * TILE, OFFICE_H * TILE, '#c8a878');
  for (let row = 0; row < OFFICE_H; row++) {
    for (let col = 0; col < OFFICE_W; col++) {
      const x = col * TILE, y = row * TILE;
      const base = (row + Math.floor(col / 2)) % 2 === 0 ? '#b89060' : '#a17143';
      sceneRect(g, x, y, TILE, TILE, base);
      sceneRect(g, x, y + 8, TILE, 1, '#8a5a2c');
      sceneRect(g, x, y + 22, TILE, 1, '#8a5a2c');
      sceneRect(g, x + TILE - 1, y, 1, TILE, '#7a4a1c');
      sceneRect(g, x, y + TILE - 1, TILE, 1, '#7a4a1c');
    }
  }
  parent.appendChild(g);
}

function renderFloorTile(parent) {
  const g = svgEl('g', { class: 'floor' });
  sceneRect(g, 0, 0, OFFICE_W * TILE, OFFICE_H * TILE, '#e2e8f0');
  for (let row = 0; row < OFFICE_H; row++) {
    for (let col = 0; col < OFFICE_W; col++) {
      const x = col * TILE, y = row * TILE;
      const dark = (row + col) % 2 === 0;
      sceneRect(g, x, y, TILE, TILE, dark ? '#cbd5e0' : '#e2e8f0');
      sceneRect(g, x, y + TILE - 1, TILE, 1, '#94a3b8');
      sceneRect(g, x + TILE - 1, y, 1, TILE, '#94a3b8');
    }
  }
  parent.appendChild(g);
}

function renderFloorCarpet(parent) {
  const g = svgEl('g', { class: 'floor' });
  sceneRect(g, 0, 0, OFFICE_W * TILE, OFFICE_H * TILE, '#831843');
  // 邊條
  for (let i = 0; i < OFFICE_W * TILE; i += 16) {
    sceneRect(g, i, 0, 8, 8, '#ec4899');
    sceneRect(g, i, OFFICE_H * TILE - 8, 8, 8, '#ec4899');
  }
  for (let i = 0; i < OFFICE_H * TILE; i += 16) {
    sceneRect(g, 0, i, 8, 8, '#ec4899');
    sceneRect(g, OFFICE_W * TILE - 8, i, 8, 8, '#ec4899');
  }
  parent.appendChild(g);
}

const FLOOR_RENDERERS = {
  'wood-plank': renderFloorWood,
  'tile': renderFloorTile,
  'carpet': renderFloorCarpet,
};


// ═══════════════════════════════════════════════════════════════════════
// 牆 patterns
// ═══════════════════════════════════════════════════════════════════════

function drawBrickWallTile(parent, x, y) {
  const base = '#3d2817', dark = '#2d1c0f', light = '#5a3a22';
  sceneRect(parent, x, y, TILE, TILE, base);
  sceneRect(parent, x + 1, y + 1, 14, 14, light);
  sceneRect(parent, x + 17, y + 1, 14, 14, light);
  sceneRect(parent, x - 7, y + 17, 14, 14, light);
  sceneRect(parent, x + 9, y + 17, 14, 14, light);
  sceneRect(parent, x + 25, y + 17, 14, 14, light);
  sceneRect(parent, x, y + 15, TILE, 2, dark);
  sceneRect(parent, x + 15, y, 2, 15, dark);
  sceneRect(parent, x + 7, y + 17, 2, 14, dark);
  sceneRect(parent, x + 23, y + 17, 2, 14, dark);
}

function drawConcreteWallTile(parent, x, y) {
  sceneRect(parent, x, y, TILE, TILE, '#475569');
  sceneRect(parent, x, y, TILE, 2, '#64748b');
  sceneRect(parent, x, y + TILE - 2, TILE, 2, '#334155');
}

function renderWallsBrick(parent) {
  const g = svgEl('g', { class: 'walls' });
  for (let col = 0; col < OFFICE_W; col++) {
    drawBrickWallTile(g, col * TILE, 0);
    drawBrickWallTile(g, col * TILE, (OFFICE_H - 1) * TILE);
  }
  for (let row = 0; row < OFFICE_H; row++) {
    drawBrickWallTile(g, 0, row * TILE);
    drawBrickWallTile(g, (OFFICE_W - 1) * TILE, row * TILE);
  }
  parent.appendChild(g);
}

function renderWallsConcrete(parent) {
  const g = svgEl('g', { class: 'walls' });
  for (let col = 0; col < OFFICE_W; col++) {
    drawConcreteWallTile(g, col * TILE, 0);
    drawConcreteWallTile(g, col * TILE, (OFFICE_H - 1) * TILE);
  }
  for (let row = 0; row < OFFICE_H; row++) {
    drawConcreteWallTile(g, 0, row * TILE);
    drawConcreteWallTile(g, (OFFICE_W - 1) * TILE, row * TILE);
  }
  parent.appendChild(g);
}

const WALL_RENDERERS = {
  'brick': renderWallsBrick,
  'concrete': renderWallsConcrete,
};


// ═══════════════════════════════════════════════════════════════════════
// 家具 generators
// ═══════════════════════════════════════════════════════════════════════

function renderDesk(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-desk' });
  sceneRect(g, x, y, 64, 40, '#5d4037');
  sceneRect(g, x, y, 64, 2, '#7a5a48');
  sceneRect(g, x, y + 38, 64, 2, '#3e2723');
  sceneRect(g, x + 62, y, 2, 40, '#3e2723');
  sceneRect(g, x + 8, y + 6, 24, 16, '#1a202c');
  sceneRect(g, x + 10, y + 8, 20, 12, '#0d9488');
  sceneRect(g, x + 8, y + 22, 24, 2, '#4a5568');
  sceneRect(g, x + 10, y + 28, 22, 6, '#1a202c');
  sceneRect(g, x + 11, y + 29, 20, 4, '#2d3748');
  sceneRect(g, x + 42, y + 12, 8, 10, '#cbd5e0');
  sceneRect(g, x + 43, y + 13, 6, 8, '#7c2d12');
  sceneRect(g, x + 38, y + 24, 16, 12, '#fef3c7');
  sceneRect(g, x + 40, y + 26, 12, 1, '#94918a');
  sceneRect(g, x + 40, y + 28, 10, 1, '#94918a');
  sceneRect(g, x + 40, y + 30, 12, 1, '#94918a');
  parent.appendChild(g);
}

function renderChair(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-chair' });
  sceneRect(g, x + 8, y, 32, 6, '#2d3748');
  sceneRect(g, x + 8, y, 32, 2, '#4a5568');
  sceneRect(g, x + 4, y + 8, 40, 22, '#1a202c');
  sceneRect(g, x + 4, y + 8, 40, 2, '#2d3748');
  sceneRect(g, x + 6, y + 30, 4, 8, '#4a5568');
  sceneRect(g, x + 38, y + 30, 4, 8, '#4a5568');
  parent.appendChild(g);
}

function renderChairmanDesk(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-chairman-desk' });
  sceneRect(g, x, y, 192, 56, '#3e2723');
  sceneRect(g, x, y, 192, 3, '#d4a017');
  sceneRect(g, x, y + 53, 192, 3, '#d4a017');
  sceneRect(g, x, y, 3, 56, '#d4a017');
  sceneRect(g, x + 189, y, 3, 56, '#d4a017');
  sceneRect(g, x + 6, y + 10, 180, 1, '#5d4037');
  sceneRect(g, x + 6, y + 30, 180, 1, '#5d4037');
  sceneRect(g, x + 60, y + 10, 72, 32, '#1a202c');
  sceneRect(g, x + 64, y + 14, 64, 24, '#1e40af');
  sceneRect(g, x + 60, y + 42, 72, 4, '#4a5568');
  sceneRect(g, x + 12, y + 18, 28, 26, '#fef3c7');
  sceneRect(g, x + 16, y + 22, 20, 1, '#94918a');
  sceneRect(g, x + 16, y + 26, 18, 1, '#94918a');
  sceneRect(g, x + 16, y + 30, 20, 1, '#94918a');
  sceneRect(g, x + 16, y + 34, 16, 1, '#94918a');
  sceneRect(g, x + 148, y + 18, 28, 6, '#92400e');
  sceneRect(g, x + 152, y + 24, 4, 16, '#92400e');
  parent.appendChild(g);
}

function renderChairmanChair(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-chairman-chair' });
  sceneRect(g, x + 8, y, 48, 16, '#1a202c');
  sceneRect(g, x + 8, y, 48, 3, '#d4a017');
  sceneRect(g, x + 10, y + 4, 44, 10, '#3e2723');
  sceneRect(g, x + 4, y + 18, 56, 28, '#1a202c');
  sceneRect(g, x + 4, y + 18, 56, 3, '#3e2723');
  sceneRect(g, x, y + 18, 6, 24, '#3e2723');
  sceneRect(g, x + 58, y + 18, 6, 24, '#3e2723');
  sceneRect(g, x + 10, y + 46, 6, 12, '#3e2723');
  sceneRect(g, x + 48, y + 46, 6, 12, '#3e2723');
  parent.appendChild(g);
}

function renderBookshelf(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-bookshelf' });
  sceneRect(g, x, y, 64, 96, '#5d4037');
  sceneRect(g, x + 2, y + 2, 60, 92, '#3e2723');
  const colors = [
    ['#c53030', '#2c5282', '#2f855a', '#d69e2e', '#7c3aed', '#1e293b'],
    ['#9c4221', '#2f855a', '#d69e2e', '#c53030', '#1e293b', '#7c3aed'],
    ['#7c3aed', '#d69e2e', '#c53030', '#2c5282', '#2f855a', '#1e293b'],
    ['#2f855a', '#c53030', '#7c3aed', '#2c5282', '#d69e2e', '#1a202c'],
  ];
  for (let shelf = 0; shelf < 4; shelf++) {
    const sy = y + 4 + shelf * 22;
    sceneRect(g, x + 2, sy + 18, 60, 2, '#5d4037');
    let bx = x + 4;
    for (let b = 0; b < 6; b++) {
      const bw = 9 + (b % 2);
      sceneRect(g, bx, sy, bw - 1, 18, colors[shelf][b]);
      sceneRect(g, bx, sy, bw - 1, 2, '#f7fafc');
      bx += bw;
    }
  }
  parent.appendChild(g);
}

function renderPlant(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-plant' });
  sceneRect(g, x + 6, y + 4, 20, 4, '#38a169');
  sceneRect(g, x + 2, y + 8, 28, 6, '#38a169');
  sceneRect(g, x + 4, y + 14, 24, 8, '#2f855a');
  sceneRect(g, x + 8, y + 22, 16, 4, '#38a169');
  sceneRect(g, x + 8, y + 6, 6, 2, '#48bb78');
  sceneRect(g, x + 16, y + 10, 6, 2, '#48bb78');
  sceneRect(g, x + 6, y + 16, 4, 4, '#48bb78');
  sceneRect(g, x + 6, y + 26, 20, 18, '#7c2d12');
  sceneRect(g, x + 6, y + 26, 20, 2, '#9c4221');
  sceneRect(g, x + 6, y + 42, 20, 2, '#4a1d0a');
  parent.appendChild(g);
}

function renderWhiteboard(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-whiteboard' });
  sceneRect(g, x, y, 192, 64, '#2d3748');
  sceneRect(g, x + 4, y + 4, 184, 56, '#f7fafc');
  sceneRect(g, x + 4, y + 4, 184, 2, '#e2e8f0');
  const letters = [
    [16, [[0,0,8,2],[-2,2,2,12],[0,12,8,2]]],
    [30, [[0,0,8,2],[-2,2,2,10],[8,2,2,10],[0,12,8,2]]],
    [44, [[0,0,2,12],[8,0,2,12],[2,12,6,2]]],
    [58, [[0,0,2,14],[8,0,2,14],[2,2,2,2],[4,4,2,2],[6,6,2,2]]],
    [74, [[0,0,8,2],[-2,2,2,12],[0,12,8,2]]],
    [88, [[0,0,2,14]]],
    [94, [[0,0,2,14],[2,12,6,2]]],
  ];
  for (const [lx, parts] of letters) {
    for (const [dx, dy, dw, dh] of parts) {
      sceneRect(g, x + lx + dx, y + 16 + dy, dw, dh, '#1a202c');
    }
  }
  sceneRect(g, x + 116, y + 18, 8, 2, '#dc2626');
  sceneRect(g, x + 122, y + 20, 2, 4, '#dc2626');
  sceneRect(g, x + 120, y + 24, 2, 2, '#dc2626');
  sceneRect(g, x + 120, y + 28, 2, 2, '#dc2626');
  sceneRect(g, x + 14, y + 40, 60, 2, '#dc2626');
  sceneRect(g, x + 78, y + 44, 50, 2, '#1e40af');
  sceneRect(g, x + 130, y + 40, 50, 2, '#2f855a');
  sceneRect(g, x + 80, y + 56, 32, 4, '#2d3748');
  sceneRect(g, x + 84, y + 58, 8, 1, '#dc2626');
  sceneRect(g, x + 96, y + 58, 8, 1, '#1e40af');
  parent.appendChild(g);
}

function renderCoffee(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-coffee' });
  sceneRect(g, x + 4, y + 2, 24, 36, '#1a202c');
  sceneRect(g, x + 4, y + 2, 24, 2, '#4a5568');
  sceneRect(g, x + 8, y + 6, 16, 6, '#0d9488');
  sceneRect(g, x + 10, y + 8, 12, 2, '#5eead4');
  sceneRect(g, x + 8, y + 14, 4, 4, '#dc2626');
  sceneRect(g, x + 14, y + 14, 4, 4, '#fbbf24');
  sceneRect(g, x + 20, y + 14, 4, 4, '#22c55e');
  sceneRect(g, x + 12, y + 22, 8, 4, '#4a5568');
  sceneRect(g, x + 14, y + 26, 4, 2, '#94a3b8');
  sceneRect(g, x + 12, y + 30, 8, 8, '#f7fafc');
  sceneRect(g, x + 13, y + 31, 6, 6, '#7c2d12');
  sceneRect(g, x + 2, y + 38, 28, 8, '#0f172a');
  sceneRect(g, x + 2, y + 38, 28, 2, '#2d3748');
  parent.appendChild(g);
}

// 新增：燈
function renderLamp(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-lamp' });
  // 燈罩
  sceneRect(g, x + 4, y, 24, 14, '#f6ad55');
  sceneRect(g, x + 4, y, 24, 3, '#dd6b20');
  sceneRect(g, x + 4, y + 11, 24, 3, '#dd6b20');
  // 柱
  sceneRect(g, x + 14, y + 14, 4, 20, '#4a5568');
  // 底座
  sceneRect(g, x + 6, y + 34, 20, 4, '#1a202c');
  sceneRect(g, x + 6, y + 36, 20, 2, '#0f172a');
  // 光暈
  sceneRect(g, x + 6, y + 3, 20, 8, '#fde68a');
  parent.appendChild(g);
}

// 新增：海報
function renderPoster(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-poster' });
  // 框
  sceneRect(g, x, y, 48, 48, '#1a202c');
  // 內容
  sceneRect(g, x + 3, y + 3, 42, 42, '#f7fafc');
  // 假裝是個 abstract logo
  sceneRect(g, x + 8, y + 8, 32, 16, '#dc2626');
  sceneRect(g, x + 14, y + 28, 20, 4, '#1a202c');
  sceneRect(g, x + 14, y + 36, 14, 4, '#1a202c');
  parent.appendChild(g);
}

// 新增：地毯（區域裝飾）
function renderCarpet(parent, x, y) {
  const g = svgEl('g', { class: 'furniture-carpet' });
  sceneRect(g, x, y, 96, 64, '#7c2d12');
  sceneRect(g, x, y, 96, 4, '#9c4221');
  sceneRect(g, x, y + 60, 96, 4, '#9c4221');
  sceneRect(g, x, y, 4, 64, '#9c4221');
  sceneRect(g, x + 92, y, 4, 64, '#9c4221');
  // 中央花紋
  sceneRect(g, x + 36, y + 24, 24, 16, '#d4a017');
  sceneRect(g, x + 42, y + 28, 12, 8, '#7c2d12');
  parent.appendChild(g);
}

const FURNITURE_RENDERERS = {
  'desk': renderDesk,
  'chair': renderChair,
  'chairman-desk': renderChairmanDesk,
  'chairman-chair': renderChairmanChair,
  'bookshelf': renderBookshelf,
  'plant': renderPlant,
  'whiteboard': renderWhiteboard,
  'coffee': renderCoffee,
  'lamp': renderLamp,
  'poster': renderPoster,
  'carpet': renderCarpet,
};

// 家具尺寸定義（M2.B editor 用）
const FURNITURE_SIZES = {
  'desk':            { w: 64, h: 40 },
  'chair':           { w: 48, h: 38 },
  'chairman-desk':   { w: 192, h: 56 },
  'chairman-chair':  { w: 64, h: 58 },
  'bookshelf':       { w: 64, h: 96 },
  'plant':           { w: 32, h: 48 },
  'whiteboard':      { w: 192, h: 64 },
  'coffee':          { w: 32, h: 48 },
  'lamp':            { w: 32, h: 38 },
  'poster':          { w: 48, h: 48 },
  'carpet':          { w: 96, h: 64 },
};


// ═══════════════════════════════════════════════════════════════════════
// renderLayout — 主入口
// 從 layout JSON 渲染整個場景
// ═══════════════════════════════════════════════════════════════════════

function renderLayout(svgRoot, layout) {
  // 1. 地板
  const floorRenderer = FLOOR_RENDERERS[layout.background?.floor] || renderFloorWood;
  floorRenderer(svgRoot);

  // 2. 牆
  const wallRenderer = WALL_RENDERERS[layout.background?.walls] || renderWallsBrick;
  wallRenderer(svgRoot);

  // 3. 家具（按陣列順序疊加 — z-order = 陣列順序）
  for (const f of layout.furniture || []) {
    const renderer = FURNITURE_RENDERERS[f.type];
    if (!renderer) {
      console.warn(`未知家具類型: ${f.type}`);
      continue;
    }
    const wrap = svgEl('g', {
      class: 'furniture',
      'data-id': f.id || '',
      'data-type': f.type,
      'data-assigned-to': f.assignedTo || '',
    });
    renderer(wrap, f.x, f.y);
    if (f.rotation) {
      const size = FURNITURE_SIZES[f.type] || { w: 32, h: 32 };
      wrap.setAttribute('transform', `rotate(${f.rotation} ${f.x + size.w / 2} ${f.y + size.h / 2})`);
    }
    svgRoot.appendChild(wrap);
  }
}
