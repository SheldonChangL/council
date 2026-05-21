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
// 1. THE CONTRARIAN
// ═══════════════════════════════════════════════════════════════════════

function buildContrarian() {
  const root = svgEl('g', { class: 'character', 'data-character': 'contrarian' });
  const p = PALETTES.contrarian;

  drawLegsBasic(root, p, p.pants, p.pants, p.shoes);

  block(root, 7, 15, 18, 16, p.coat);
  block(root, 7, 28, 18, 3, p.coatDark);
  block(root, 11, 15, 10, 2, p.coatDark);
  block(root, 12, 15, 8, 1, p.coatLight);
  block(root, 6, 29, 2, 4, p.coat);
  block(root, 24, 29, 2, 4, p.coat);

  block(root, 8, 20, 7, 4, p.coatDark);
  block(root, 8, 20, 1, 4, p.coat);
  block(root, 15, 22, 9, 4, p.coatDark);
  block(root, 22, 22, 2, 4, p.skin);

  drawHeadBasic(root, p);

  block(root, 10, 3, 12, 1, p.hair);
  block(root, 9, 4, 14, 2, p.hair);
  block(root, 12, 5, 9, 1, p.hairLight);
  block(root, 9, 6, 1, 2, p.hair);
  block(root, 22, 6, 1, 2, p.hair);

  block(root, 13, 7, 2, 1, p.hair);
  block(root, 17, 7, 2, 1, p.hair);
  drawEyes(root, p);

  block(root, 16, 8, 4, 1, p.monocleRing);
  block(root, 16, 11, 4, 1, p.monocleRing);
  block(root, 16, 9, 1, 2, p.monocleRing);
  block(root, 19, 9, 1, 2, p.monocleRing);
  block(root, 17, 9, 2, 2, p.monocleGlass);
  block(root, 17, 9, 1, 1, p.eyeWhite);
  block(root, 20, 11, 1, 3, p.monocleRing);

  drawMouth(root, p, 'frown');
  return root;
}


// ═══════════════════════════════════════════════════════════════════════
// 2. FIRST PRINCIPLES THINKER
// ═══════════════════════════════════════════════════════════════════════

function buildFirstPrinciples() {
  const root = svgEl('g', { class: 'character', 'data-character': 'first-principles' });
  const p = PALETTES.firstPrinciples;

  drawLegsBasic(root, p, p.pants, p.pants, p.shoes);

  block(root, 7, 15, 18, 17, p.robe);
  block(root, 7, 30, 18, 2, p.robeDark);
  block(root, 13, 15, 6, 2, p.robeShadow);
  block(root, 14, 17, 4, 1, p.robeShadow);
  block(root, 7, 22, 18, 1, p.robeShadow);

  block(root, 5, 22, 4, 5, p.robe);
  block(root, 5, 26, 4, 1, p.robeDark);
  block(root, 4, 25, 1, 2, p.skin);

  block(root, 5, 26, 8, 4, p.bookCover);
  block(root, 6, 27, 6, 2, p.bookPages);
  block(root, 8, 26, 1, 4, p.bookCover);

  block(root, 23, 22, 3, 6, p.robe);
  block(root, 23, 27, 3, 1, p.skinDark);
  block(root, 24, 28, 2, 1, p.skin);

  drawHeadBasic(root, p);

  block(root, 12, 3, 8, 1, p.skinDark);
  block(root, 9, 4, 2, 6, p.hairLight);
  block(root, 21, 4, 2, 6, p.hairLight);
  block(root, 8, 6, 1, 3, p.hair);
  block(root, 23, 6, 1, 3, p.hair);

  block(root, 12, 8, 3, 1, p.glasses);
  block(root, 12, 11, 3, 1, p.glasses);
  block(root, 12, 9, 1, 2, p.glasses);
  block(root, 14, 9, 1, 2, p.glasses);
  block(root, 17, 8, 3, 1, p.glasses);
  block(root, 17, 11, 3, 1, p.glasses);
  block(root, 17, 9, 1, 2, p.glasses);
  block(root, 19, 9, 1, 2, p.glasses);
  block(root, 15, 9, 2, 1, p.glasses);
  block(root, 13, 9, 1, 2, p.eyeWhite);
  block(root, 18, 9, 1, 2, p.eyeWhite);

  block(root, 13, 12, 6, 1, p.beard);
  block(root, 12, 13, 8, 2, p.beard);
  block(root, 13, 14, 6, 1, p.beardDark);
  block(root, 14, 15, 4, 1, p.beard);
  block(root, 15, 16, 2, 1, p.beardDark);

  return root;
}


// ═══════════════════════════════════════════════════════════════════════
// 3. THE EXPANSIONIST
// ═══════════════════════════════════════════════════════════════════════

function buildExpansionist() {
  const root = svgEl('g', { class: 'character', 'data-character': 'expansionist' });
  const p = PALETTES.expansionist;

  drawLegsBasic(root, p, p.pants, p.pants, p.shoes);
  block(root, 11, 30, 4, 1, p.pantsDark);
  block(root, 17, 30, 4, 1, p.pantsDark);

  block(root, 5, 16, 22, 14, p.cape);
  block(root, 5, 28, 22, 2, p.capeDark);
  block(root, 5, 16, 1, 14, p.capeDark);
  block(root, 26, 16, 1, 14, p.capeDark);
  block(root, 4, 22, 1, 6, p.cape);
  block(root, 27, 22, 1, 6, p.cape);
  block(root, 3, 26, 1, 4, p.capeDark);
  block(root, 28, 26, 1, 4, p.capeDark);

  block(root, 10, 17, 12, 13, p.shirt);
  block(root, 10, 23, 12, 2, p.belt);
  block(root, 15, 23, 2, 2, p.capeDark);

  block(root, 11, 15, 10, 2, p.cape);
  block(root, 15, 16, 2, 1, p.belt);

  block(root, 8, 20, 3, 5, p.shirt);
  block(root, 8, 24, 3, 1, p.skinDark);
  block(root, 8, 25, 2, 1, p.skin);

  block(root, 21, 20, 3, 5, p.shirt);
  block(root, 23, 21, 2, 4, p.skin);
  block(root, 24, 19, 5, 3, p.telescope);
  block(root, 24, 21, 5, 1, p.telescopeDark);
  block(root, 28, 19, 1, 3, p.telescopeDark);
  block(root, 28, 20, 1, 1, p.shirt);

  drawHeadBasic(root, p);

  block(root, 10, 1, 12, 1, p.hair);
  block(root, 9, 2, 14, 2, p.hair);
  block(root, 8, 3, 16, 1, p.hair);
  block(root, 9, 4, 14, 2, p.hairLight);
  block(root, 11, 6, 10, 1, p.hairLight);
  block(root, 9, 5, 1, 3, p.hair);
  block(root, 22, 5, 1, 3, p.hair);
  block(root, 14, 0, 2, 1, p.hair);
  block(root, 18, 0, 2, 1, p.hair);

  block(root, 13, 9, 2, 2, p.iris);
  block(root, 17, 9, 2, 2, p.iris);
  block(root, 13, 9, 1, 1, p.star);
  block(root, 18, 9, 1, 1, p.star);
  block(root, 14, 10, 1, 1, p.shirt);
  block(root, 17, 10, 1, 1, p.shirt);

  drawMouth(root, p, 'smile');
  return root;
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
// 6. CHAIRMAN (Boss)
// ═══════════════════════════════════════════════════════════════════════

function buildChairman() {
  const root = svgEl('g', { class: 'character', 'data-character': 'chairman' });
  const p = PALETTES.chairman;

  drawLegsBasic(root, p, p.pants, p.pants, p.shoes);
  block(root, 12, 30, 1, 12, '#334155');
  block(root, 19, 30, 1, 12, '#334155');

  block(root, 7, 15, 18, 17, p.suit);
  block(root, 7, 29, 18, 3, p.suitDark);
  block(root, 6, 27, 1, 5, p.suit);
  block(root, 25, 27, 1, 5, p.suit);
  block(root, 6, 30, 1, 2, p.suitDark);
  block(root, 25, 30, 1, 2, p.suitDark);

  block(root, 10, 15, 12, 1, p.suitDark);
  block(root, 11, 16, 10, 1, p.suitDark);
  block(root, 12, 17, 8, 1, p.suitDark);
  block(root, 11, 15, 2, 1, p.suitLight);
  block(root, 19, 15, 2, 1, p.suitLight);
  block(root, 10, 16, 1, 8, p.suitDark);
  block(root, 21, 16, 1, 8, p.suitDark);

  block(root, 13, 17, 6, 8, p.shirt);
  block(root, 13, 17, 1, 8, p.shirtShadow);
  block(root, 18, 17, 1, 8, p.shirtShadow);

  block(root, 15, 17, 2, 9, p.tie);
  block(root, 15, 18, 1, 9, p.tieStripe);
  block(root, 14, 16, 4, 2, p.tie);
  block(root, 14, 16, 4, 1, p.tieStripe);

  block(root, 14, 22, 4, 1, p.tieClip);
  block(root, 12, 19, 1, 1, p.tieClip);

  block(root, 8, 21, 8, 5, p.suit);
  block(root, 8, 25, 8, 1, p.suitDark);
  block(root, 15, 23, 1, 3, p.skin);
  block(root, 14, 23, 2, 2, p.watch);
  block(root, 14, 23, 2, 1, p.watchMetal);
  block(root, 14, 24, 1, 1, p.suitLight);

  block(root, 13, 24, 11, 5, p.suit);
  block(root, 13, 24, 11, 1, p.suitDark);
  block(root, 13, 28, 11, 1, p.suitDark);
  block(root, 22, 25, 2, 3, p.skin);
  block(root, 22, 27, 2, 1, p.skinDark);

  drawHeadBasic(root, p);

  block(root, 10, 3, 12, 1, p.hair);
  block(root, 9, 4, 14, 2, p.hair);
  block(root, 11, 5, 8, 1, p.hairLight);
  block(root, 12, 6, 5, 1, p.hair);
  block(root, 17, 5, 4, 1, p.hairLight);
  block(root, 18, 5, 3, 1, p.hair);
  block(root, 9, 6, 1, 3, p.hair);
  block(root, 22, 6, 1, 3, p.hair);
  block(root, 9, 7, 1, 1, p.hair);
  block(root, 22, 7, 1, 1, p.hair);

  block(root, 12, 9, 3, 1, p.iris);
  block(root, 17, 9, 3, 1, p.iris);
  block(root, 12, 7, 3, 1, p.hair);
  block(root, 17, 7, 3, 1, p.hair);
  block(root, 12, 8, 3, 1, p.skinDark);
  block(root, 17, 8, 3, 1, p.skinDark);

  block(root, 14, 12, 4, 1, p.mouthLine);
  block(root, 13, 12, 1, 1, p.mouthLine);
  block(root, 18, 12, 1, 1, p.mouthLine);

  block(root, 11, 13, 10, 1, p.skinDark);
  block(root, 12, 14, 8, 1, p.skin);

  return root;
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
