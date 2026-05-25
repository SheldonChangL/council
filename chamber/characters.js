// ═══════════════════════════════════════════════════════════════════════
// Council Office — 6 隻角色 SVG generator
// 共用於 chamber-c1 / chamber-c2 / chamber-c3
//
// viewBox 64×96 SVG units（每個 logical pixel = 2 units → 32×48 grid）
// ═══════════════════════════════════════════════════════════════════════

const NS = 'http://www.w3.org/2000/svg';
const PX = 2;

function svgEl(tag, attrs = {}, children = []) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== null && v !== undefined) el.setAttribute(k, v);
  }
  for (const c of children) el.appendChild(c);
  return el;
}

function block(parent, x, y, w, h, fill, stroke = null) {
  const attrs = {
    x: x * PX, y: y * PX,
    width: w * PX, height: h * PX,
    fill: fill || 'none',
    'shape-rendering': 'crispEdges',
  };
  if (stroke) {
    attrs.stroke = stroke;
    attrs['stroke-width'] = 1;
  }
  parent.appendChild(svgEl('rect', attrs));
}


// ═══════════════════════════════════════════════════════════════════════
// PALETTES
// ═══════════════════════════════════════════════════════════════════════

const PALETTES = {
  contrarian: {
    skin: '#f4d4b8', skinDark: '#d4a988',
    hair: '#1a1410', hairLight: '#2c2417',
    eyeWhite: '#f7fafc', iris: '#1a202c', mouthLine: '#5a3220',
    coat: '#4a5568', coatDark: '#2d3748', coatLight: '#64748b',
    pants: '#1e293b', shoes: '#0f1419',
    monocleRing: '#d4af37', monocleGlass: '#7c2d12',
  },
  firstPrinciples: {
    skin: '#e8c4a0', skinDark: '#c89880',
    hair: '#6b6358', hairLight: '#94918a',
    eyeWhite: '#f7fafc', iris: '#1a202c', mouthLine: '#5a3220',
    beard: '#c4c0b8', beardDark: '#94918a',
    robe: '#f7fafc', robeDark: '#cbd5e0', robeShadow: '#e2e8f0',
    pants: '#a0aec0', shoes: '#2d3748',
    glasses: '#1a202c',
    bookCover: '#7c2d12', bookPages: '#fef3c7',
  },
  expansionist: {
    skin: '#f4d4b8', skinDark: '#d4a988',
    hair: '#d97706', hairLight: '#ed8936',
    eyeWhite: '#f7fafc', iris: '#1a202c', star: '#fbd38d', mouthLine: '#5a3220',
    cape: '#c53030', capeDark: '#9b2c2c', capeLight: '#e53e3e',
    shirt: '#f7fafc',
    pants: '#2c5282', pantsDark: '#2a4365',
    belt: '#d4a017', shoes: '#744210',
    telescope: '#4a5568', telescopeDark: '#2d3748',
  },
  outsider: {
    skin: '#fbd9b8', skinDark: '#d4a988',
    hair: '#92400e', hairLight: '#b45309',
    eyeWhite: '#f7fafc', iris: '#1a202c', mouthLine: '#5a3220',
    shirt: '#ecc94b', shirtDark: '#d69e2e',
    pants: '#2b6cb0', pantsDark: '#2c5282',
    shoes: '#1a202c',
    question: '#dd6b20', questionLight: '#f6ad55',
  },
  executor: {
    skin: '#f4d4b8', skinDark: '#d4a988',
    hair: '#1a202c',
    eyeWhite: '#f7fafc', iris: '#1a202c', mouthLine: '#5a3220',
    helmet: '#fbb040', helmetDark: '#d69e2e', helmetStrap: '#744210',
    vest: '#dd6b20', vestDark: '#c05621', stripe: '#f6e05e',
    pants: '#744210', pantsDark: '#52301a',
    shoes: '#1a202c',
    toolbox: '#c53030', toolboxDark: '#7c2d12', toolboxHandle: '#1a202c',
  },
  chairman: {
    skin: '#f5d4a8', skinDark: '#d4a878',
    hair: '#0f0a08', hairLight: '#2c2417',
    eyeWhite: '#f7fafc', iris: '#1a202c', mouthLine: '#5a3220',
    suit: '#94a3b8', suitDark: '#64748b', suitLight: '#cbd5e0',
    shirt: '#1a202c', shirtShadow: '#0f172a',
    tie: '#cbd5e0', tieStripe: '#94a3b8',
    tieClip: '#d4a017',
    watch: '#1a202c', watchMetal: '#cbd5e0',
    pants: '#475569', shoes: '#0f0f0f',
  },
};


// ═══════════════════════════════════════════════════════════════════════
// 共用 building blocks
// ═══════════════════════════════════════════════════════════════════════

function drawLegsBasic(parent, p, leftColor, rightColor, shoeColor) {
  block(parent, 11, 30, 4, 12, leftColor);
  block(parent, 17, 30, 4, 12, rightColor || leftColor);
  block(parent, 10, 42, 5, 2, shoeColor);
  block(parent, 17, 42, 5, 2, shoeColor);
}

function drawHeadBasic(parent, p) {
  block(parent, 11, 4, 10, 10, p.skin);
  block(parent, 11, 13, 10, 1, p.skinDark);
  block(parent, 10, 8, 1, 3, p.skin);
  block(parent, 21, 8, 1, 3, p.skin);
  block(parent, 10, 10, 1, 1, p.skinDark);
  block(parent, 21, 10, 1, 1, p.skinDark);
  block(parent, 13, 14, 6, 2, p.skinDark);
  block(parent, 14, 14, 4, 1, p.skin);
}

function drawEyes(parent, p, opts = {}) {
  const { mood = 'neutral' } = opts;
  block(parent, 13, 9, 2, 1, p.iris);
  block(parent, 17, 9, 2, 1, p.iris);
  if (mood === 'focused') {
    block(parent, 13, 8, 3, 1, p.hair || p.iris);
    block(parent, 17, 8, 3, 1, p.hair || p.iris);
  }
}

function drawMouth(parent, p, type = 'neutral') {
  if (type === 'frown') {
    block(parent, 14, 12, 4, 1, p.mouthLine);
    block(parent, 13, 11, 1, 1, p.mouthLine);
    block(parent, 18, 11, 1, 1, p.mouthLine);
  } else if (type === 'smile') {
    block(parent, 14, 12, 4, 1, p.mouthLine);
    block(parent, 13, 11, 1, 1, p.mouthLine);
    block(parent, 18, 11, 1, 1, p.mouthLine);
    block(parent, 13, 12, 1, 1, p.mouthLine);
    block(parent, 18, 12, 1, 1, p.mouthLine);
  } else if (type === 'crooked') {
    block(parent, 13, 12, 3, 1, p.mouthLine);
    block(parent, 16, 11, 2, 1, p.mouthLine);
  } else if (type === 'flat') {
    block(parent, 14, 12, 4, 1, p.mouthLine);
  } else {
    block(parent, 15, 12, 2, 1, p.mouthLine);
  }
}


// ═══════════════════════════════════════════════════════════════════════
// PNG sprite characters — 4 個角色用 isometric pixel art sprite
// ═══════════════════════════════════════════════════════════════════════

const SPRITE_BASE = 'sprites/';
const SPRITE_CONFIG = {
  p0: { file: 'p0.png', w: 376, h: 584 },  // Chairman (左 1)
  p1: { file: 'p1.png', w: 393, h: 573 },  // 黑髮眼鏡藍西裝
  p2: { file: 'p2.png', w: 322, h: 554 },  // 長棕髮米色衣 (沙發)
  p3: { file: 'p3.png', w: 414, h: 578 },  // 黑亂髮黑外套
};

/** sprite 角色：底中央對齊 (32, 96)（與 SVG 角色腳同位置）。
 *  sprite 顯示 width=80, 高度按比例。SPRITE_BASE 在 inline mode 可被改為 dataURL。 */
function buildSpriteCharacter(spriteKey, charId) {
  const root = svgEl('g', { class: 'character', 'data-character': charId });
  const cfg = SPRITE_CONFIG[spriteKey];
  const dispW = 80;
  const dispH = Math.round(dispW * cfg.h / cfg.w);
  const xOff = 32 - dispW / 2;       // 居中於 character viewBox x=32
  const yOff = 96 - dispH;           // 底邊對齊 viewBox y=96 (腳位置)
  const src = (typeof SPRITE_DATA_URLS !== 'undefined' && SPRITE_DATA_URLS[spriteKey])
    ? SPRITE_DATA_URLS[spriteKey]
    : SPRITE_BASE + cfg.file;
  root.appendChild(svgEl('image', {
    href: src,
    'xlink:href': src,
    x: xOff,
    y: yOff,
    width: dispW,
    height: dispH,
    preserveAspectRatio: 'xMidYMax meet',
  }));
  return root;
}


// ═══════════════════════════════════════════════════════════════════════
// 1. THE CONTRARIAN — PNG sprite p1
// ═══════════════════════════════════════════════════════════════════════

function buildContrarian() {
  return buildSpriteCharacter('p1', 'contrarian');
}


// ═══════════════════════════════════════════════════════════════════════
// 2. FIRST PRINCIPLES THINKER — PNG sprite p2
// ═══════════════════════════════════════════════════════════════════════

function buildFirstPrinciples() {
  return buildSpriteCharacter('p2', 'first-principles');
}


// ═══════════════════════════════════════════════════════════════════════
// 3. THE EXPANSIONIST — PNG sprite p3
// ═══════════════════════════════════════════════════════════════════════

function buildExpansionist() {
  return buildSpriteCharacter('p3', 'expansionist');
}


// ═══════════════════════════════════════════════════════════════════════
// 4. THE OUTSIDER
// ═══════════════════════════════════════════════════════════════════════

function buildOutsider() {
  const root = svgEl('g', { class: 'character', 'data-character': 'outsider' });
  const p = PALETTES.outsider;

  drawLegsBasic(root, p, p.pants, p.pants, p.shoes);
  block(root, 11, 31, 4, 1, p.pantsDark);
  block(root, 17, 31, 4, 1, p.pantsDark);
  block(root, 14, 30, 1, 12, p.pantsDark);
  block(root, 18, 30, 1, 12, p.pantsDark);

  block(root, 8, 15, 16, 15, p.shirt);
  block(root, 8, 28, 16, 2, p.shirtDark);
  block(root, 13, 15, 6, 2, p.shirtDark);

  block(root, 5, 17, 3, 8, p.shirt);
  block(root, 5, 24, 3, 2, p.skinDark);
  block(root, 4, 25, 2, 1, p.skin);
  block(root, 4, 26, 2, 1, p.skinDark);
  block(root, 24, 17, 3, 8, p.shirt);
  block(root, 24, 24, 3, 2, p.skinDark);
  block(root, 26, 25, 2, 1, p.skin);
  block(root, 26, 26, 2, 1, p.skinDark);

  drawHeadBasic(root, p);

  block(root, 10, 3, 12, 1, p.hair);
  block(root, 9, 4, 14, 2, p.hair);
  block(root, 11, 5, 9, 1, p.hairLight);
  block(root, 11, 2, 2, 1, p.hair);
  block(root, 15, 2, 1, 1, p.hair);
  block(root, 19, 2, 2, 1, p.hair);
  block(root, 9, 6, 1, 3, p.hair);
  block(root, 22, 6, 1, 3, p.hair);

  block(root, 13, 7, 2, 1, p.hair);
  block(root, 17, 6, 2, 1, p.hair);
  drawEyes(root, p);
  drawMouth(root, p, 'crooked');

  block(root, 15, -2, 3, 1, p.question);
  block(root, 14, -1, 1, 1, p.question);
  block(root, 18, -1, 1, 1, p.question);
  block(root, 17, 0, 1, 1, p.question);
  block(root, 16, 1, 1, 1, p.question);
  block(root, 16, 3, 1, 1, p.question);
  block(root, 16, -2, 1, 1, p.questionLight);

  return root;
}


// ═══════════════════════════════════════════════════════════════════════
// 5. THE EXECUTOR
// ═══════════════════════════════════════════════════════════════════════

function buildExecutor() {
  const root = svgEl('g', { class: 'character', 'data-character': 'executor' });
  const p = PALETTES.executor;

  drawLegsBasic(root, p, p.pants, p.pants, p.shoes);
  block(root, 11, 30, 4, 1, p.pantsDark);
  block(root, 17, 30, 4, 1, p.pantsDark);
  block(root, 10, 43, 5, 1, p.helmet);
  block(root, 17, 43, 5, 1, p.helmet);

  block(root, 7, 15, 18, 16, p.vest);
  block(root, 7, 29, 18, 2, p.vestDark);
  block(root, 7, 22, 18, 1, p.stripe);
  block(root, 7, 25, 18, 1, p.stripe);
  block(root, 15, 15, 2, 16, p.vestDark);
  block(root, 13, 15, 6, 2, p.vestDark);
  block(root, 14, 15, 4, 1, p.skinDark);

  block(root, 5, 17, 3, 8, p.vest);
  block(root, 5, 24, 3, 2, p.skinDark);
  block(root, 4, 25, 2, 2, p.skin);

  block(root, 1, 26, 7, 5, p.toolbox);
  block(root, 1, 30, 7, 1, p.toolboxDark);
  block(root, 1, 26, 7, 1, p.toolboxDark);
  block(root, 3, 25, 3, 1, p.toolboxHandle);
  block(root, 3, 24, 1, 1, p.toolboxHandle);
  block(root, 5, 24, 1, 1, p.toolboxHandle);
  block(root, 4, 28, 1, 1, p.helmet);

  block(root, 24, 17, 3, 7, p.vest);
  block(root, 24, 22, 3, 2, p.skinDark);
  block(root, 24, 24, 2, 1, p.skin);

  drawHeadBasic(root, p);
  block(root, 10, 6, 12, 1, p.hair);

  block(root, 9, 1, 14, 2, p.helmet);
  block(root, 8, 3, 16, 2, p.helmet);
  block(root, 8, 5, 16, 1, p.helmetDark);
  block(root, 8, 6, 16, 1, p.helmetStrap);
  block(root, 15, 1, 2, 4, p.helmetDark);
  block(root, 11, 3, 2, 2, p.helmetDark);
  block(root, 19, 3, 2, 2, p.helmetDark);

  drawEyes(root, p, { mood: 'focused' });
  drawMouth(root, p, 'flat');

  return root;
}


// ═══════════════════════════════════════════════════════════════════════
// 6. CHAIRMAN — PNG sprite p0
// ═══════════════════════════════════════════════════════════════════════

function buildChairman() {
  return buildSpriteCharacter('p0', 'chairman');
}


// ═══════════════════════════════════════════════════════════════════════
// Roster
// ═══════════════════════════════════════════════════════════════════════

const CHARACTERS = [
  { id: 'contrarian', name: 'The Contrarian', tagline: '專找漏洞、戳破假設', build: buildContrarian },
  { id: 'first-principles', name: 'First Principles Thinker', tagline: '把問題拆到最底層', build: buildFirstPrinciples },
  { id: 'expansionist', name: 'The Expansionist', tagline: '看見被低估的上行空間', build: buildExpansionist },
  { id: 'outsider', name: 'The Outsider', tagline: '零脈絡、純看眼前', build: buildOutsider },
  { id: 'executor', name: 'The Executor', tagline: '只問週一怎麼做', build: buildExecutor },
  { id: 'chairman', name: 'Chairman', tagline: '主席 · 最終拍板', build: buildChairman, isChairman: true },
];
