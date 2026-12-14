const DEFAULT_GROUPS = [
  {
    groupName: 'Стены (Exterior)',
    color: '#64748b',
    openByDefault: true,
    items: [
      { id: 'Wall_2m', name: 'Wall_2m', kind: 'edge', scope: 'exterior', len: 2, color: '#64748b', short: 'W2' },
      { id: 'Wall_3m', name: 'Wall_3m', kind: 'edge', scope: 'exterior', len: 3, color: '#475569', short: 'W3' },
      { id: 'Wall_4m', name: 'Wall_4m', kind: 'edge', scope: 'exterior', len: 4, color: '#334155', short: 'W4' }
    ]
  },
  {
    groupName: 'Окна (Exterior)',
    color: '#3b82f6',
    openByDefault: false,
    items: [
      { id: 'Window_2m', name: 'Window_2m', kind: 'edge', scope: 'exterior', len: 2, color: '#3b82f6', short: 'O2' },
      { id: 'Window_3m', name: 'Window_3m', kind: 'edge', scope: 'exterior', len: 3, color: '#2563eb', short: 'O3' },
      { id: 'Window_4m', name: 'Window_4m', kind: 'edge', scope: 'exterior', len: 4, color: '#1d4ed8', short: 'O4' }
    ]
  },
  {
    groupName: 'Двери (Exterior)',
    color: '#f59e0b',
    openByDefault: false,
    items: [
      { id: 'Door_2m', name: 'Door_2m', kind: 'edge', scope: 'exterior', len: 2, color: '#f59e0b', short: 'D2' },
      { id: 'Door_3m', name: 'Door_3m', kind: 'edge', scope: 'exterior', len: 3, color: '#d97706', short: 'D3' },
      { id: 'Door_4m', name: 'Door_4m', kind: 'edge', scope: 'exterior', len: 4, color: '#b45309', short: 'D4' }
    ]
  },
  {
    groupName: 'Пол (Floors)',
    color: '#10b981',
    openByDefault: false,
    items: [
      { id: 'Floor_2x2', name: 'Floor_2x2', kind: 'floor', w: 2, h: 2, color: '#10b981', short: '2×2' },
      { id: 'Floor_3x3', name: 'Floor_3x3', kind: 'floor', w: 3, h: 3, color: '#059669', short: '3×3' },
      { id: 'Floor_4x4', name: 'Floor_4x4', kind: 'floor', w: 4, h: 4, color: '#047857', short: '4×4' }
    ]
  },
  {
    groupName: 'Фундамент (Внешний край)',
    color: '#ef4444',
    openByDefault: false,
    items: [
      { id: 'Foundation_2m', name: 'Foundation_2m', kind: 'foundation_edge', len: 2, color: '#dc2626', short: 'F2' },
      { id: 'Foundation_3m', name: 'Foundation_3m', kind: 'foundation_edge', len: 3, color: '#b91c1c', short: 'F3' },
      { id: 'Foundation_4m', name: 'Foundation_4m', kind: 'foundation_edge', len: 4, color: '#991b1b', short: 'F4' }
    ]
  },
  {
    groupName: 'Лестницы (Stairs)',
    color: '#a855f7',
    openByDefault: false,
    items: [
      { id: 'Stairs_Ext_1x2', name: 'Stairs_Ext_1x2 (Внеш.)', kind: 'stairs', w: 1, h: 2, color: '#9333ea', short: 'SE' },
      { id: 'Stairs_Int_1x3', name: 'Stairs_Int_1x3 (Внутр.)', kind: 'stairs', w: 1, h: 3, color: '#7e22ce', short: 'SI' }
    ]
  },
  {
    groupName: 'Пропсы (Props)',
    color: '#06b6d4',
    openByDefault: false,
    items: [
      { id: 'Prop_1x1', name: 'Prop_1x1', kind: 'prop', w: 1, h: 1, color: '#0891b2', short: 'P1' },
      { id: 'Prop_2x1', name: 'Prop_2x1', kind: 'prop', w: 2, h: 1, color: '#0e7490', short: 'P2' }
    ]
  }
];

const GROUP_STYLES = {
  Walls:      { title: 'Стены (Walls)', color: '#64748b' },
  Windows:    { title: 'Окна (Windows)', color: '#3b82f6' },
  Doors:      { title: 'Двери (Doors)', color: '#f59e0b' },
  Floors:     { title: 'Пол (Floors)', color: '#10b981' },
  Foundation: { title: 'Фундамент (Внешний край)', color: '#ef4444' },
  Stairs:     { title: 'Лестницы (Stairs)', color: '#a855f7' },
  Props:      { title: 'Пропсы (Props)', color: '#06b6d4' },
  Walls_exterior:   { title: 'Стены (Exterior)', color: '#64748b' },
  Walls_interior:   { title: 'Стены (Interior)', color: '#a8a29e' },
  Windows_exterior: { title: 'Окна (Exterior)', color: '#3b82f6' },
  Windows_interior: { title: 'Окна (Interior)', color: '#60a5fa' },
  Doors_exterior:   { title: 'Двери (Exterior)', color: '#f59e0b' },
  Doors_interior:   { title: 'Двери (Interior)', color: '#fbbf24' }
};

const ERASE_CLICK_TOOL = { id: 'erase_click', name: 'Ластик (клик)', isErase: true, eraseMode: 'click' };
const ERASE_HOLD_TOOL  = { id: 'erase_hold',  name: 'Ластик (зажатие)', isErase: true, eraseMode: 'hold' };

let moduleGroups = structuredClone(DEFAULT_GROUPS);
let selectedTool = moduleGroups[0].items[0];
let rotation = 0;
let placedModules = [];
let currentCols = 14;
let currentRows = 14;
let cellSize = 32;
let previewEl = null;
let currentSeed = 1;
let isPointerDown = false;

const paletteEl = document.getElementById('palette');
const workspaceEl = document.querySelector('.workspace');
const gridEl = document.getElementById('grid');
const bottomSheet = document.getElementById('bottomSheet');
const sheetToggle = document.getElementById('sheetToggle');

const hudBlockShape = document.getElementById('hudBlockShape');
const hudBlockName = document.getElementById('hudBlockName');
const hudBlockAngle = document.getElementById('hudBlockAngle');
const rotLeftBtn = document.getElementById('rotLeftBtn');
const rotRightBtn = document.getElementById('rotRightBtn');
const fileInput = document.getElementById('fileInput');
const catalogInput = document.getElementById('catalogInput');

if (sheetToggle) {
  sheetToggle.onclick = () => bottomSheet.classList.toggle('open');
}

function getAllModules() {
  return moduleGroups.flatMap(g => g.items);
}

function isEdgeKind(kind) {
  return kind === 'edge' || kind === 'foundation_edge';
}

function getFoundationOutward(rot) {
  if (rot === 0)   return { dx: 0,  dy: 1,  label: '▼ Снаружи (Низ)' };
  if (rot === 180) return { dx: 0,  dy: -1, label: '▲ Снаружи (Верх)' };
  if (rot === 90)  return { dx: -1, dy: 0,  label: '◄ Снаружи (Лево)' };
  return                  { dx: 1,  dy: 0,  label: '► Снаружи (Право)' };
}

// ==========================================
// ПОРТ ПРОЦЕДУРНОГО ГЕНЕРАТОРА ИЗ BLENDER
// ==========================================

function mulberry32(seed) {
  let a = seed >>> 0;
  return function() {
    a |= 0;
    a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

function partitionLength(totalLen) {
  totalLen = Math.round(totalLen);
  if (totalLen < 2) return [];
  const dp = { 0: [] };
  for (let i = 2; i <= totalLen; i++) {
    for (const step of [4, 3, 2]) {
      if (dp[i - step] !== undefined) {
        dp[i] = [...dp[i - step], step].sort((a, b) => b - a);
        break;
      }
    }
  }
  return dp[totalLen] || [];
}

function generateRoomsLayout(width, depth, targetRooms, rng) {
  const rooms = [{ x: 0, y: 0, w: width, d: depth }];
  const walls = [];

  while (rooms.length < targetRooms) {
    const splittable = [];
    rooms.forEach((r, idx) => {
      const canX = r.w >= 4;
      const canY = r.d >= 4;
      if (canX || canY) splittable.push({ idx, r, canX, canY });
    });
    if (!splittable.length) break;

    splittable.sort((a, b) => (b.r.w * b.r.d) - (a.r.w * a.r.d));
    const { idx, r, canX, canY } = splittable[0];

    let splitVertical;
    if (canX && canY) {
      splitVertical = r.w !== r.d ? (r.w > r.d) : (rng() < 0.5);
    } else {
      splitVertical = canX;
    }

    if (splitVertical) {
      const cuts = [];
      for (let sx = r.x + 2; sx <= r.x + r.w - 2; sx++) cuts.push(sx);
      if (!cuts.length) break;
      const sx = cuts[Math.floor(rng() * cuts.length)];
      rooms.splice(idx, 1);
      rooms.push({ x: r.x, y: r.y, w: sx - r.x, d: r.d });
      rooms.push({ x: sx, y: r.y, w: (r.x + r.w) - sx, d: r.d });
      walls.push({ x1: sx, y1: r.y, x2: sx, y2: r.y + r.d, hasDoor: true });
    } else {
      const cuts = [];
      for (let sy = r.y + 2; sy <= r.y + r.d - 2; sy++) cuts.push(sy);
      if (!cuts.length) break;
      const sy = cuts[Math.floor(rng() * cuts.length)];
      rooms.splice(idx, 1);
      rooms.push({ x: r.x, y: r.y, w: r.w, d: sy - r.y });
      rooms.push({ x: r.x, y: sy, w: r.w, d: (r.y + r.d) - sy });
      walls.push({ x1: r.x, y1: sy, x2: r.x + r.w, y2: sy, hasDoor: true });
    }
  }
  return { rooms, interiorWalls: walls };
}

function findEdgeModByLen(kindPrefix, len, scope = null) {
  const all = getAllModules().filter(
    m => isEdgeKind(m.kind) && m.id.toLowerCase().startsWith(kindPrefix)
  );
  if (!all.length) return null;

  let pool = all;
  if (scope) {
    const scoped = all.filter(m => m.scope === scope);
    if (scoped.length) {
      pool = scoped;
    } else if (scope === 'exterior') {
      const nonInt = all.filter(m => m.scope !== 'interior');
      if (nonInt.length) pool = nonInt;
    }
  }

  return (
    pool.find(m => m.len === len) ||
    pool[0] ||
    all.find(m => m.len === len) ||
    all[0] ||
    null
  );
}

function findFloorModBySize(cLen, rLen) {
  const floors = getAllModules().filter(m => m.kind === 'floor');
  return floors.find(f => (f.w === cLen && f.h === rLen) || (f.w === rLen && f.h === cLen)) || floors[0] || null;
}

function generateRandomHouse() {
  currentSeed = Math.floor(Math.random() * 99999) + 1;
  const seedTag = document.getElementById('seedTag');
  if (seedTag) seedTag.textContent = `Seed: ${currentSeed}`;
  const rng = mulberry32(currentSeed);

  const houseType = document.getElementById('houseType').value;
  const targetRooms = Math.max(1, parseInt(document.getElementById('genRooms')?.value) || 3);
  const withFoundation = document.getElementById('genFound')?.checked ?? false;

  const maxW = currentCols - 2;
  const maxD = currentRows - 2;
  if (maxW < 4 || maxD < 4) {
    alert('Сетка слишком маленькая для генерации (нужно минимум 6×6)!');
    return;
  }

  const evenWidths = [];
  for (let w = 6; w <= maxW; w += 2) evenWidths.push(w);
  const evenDepths = [];
  for (let d = 6; d <= maxD; d += 2) evenDepths.push(d);

  const houseW = evenWidths.length ? evenWidths[Math.floor(rng() * evenWidths.length)] : maxW;
  const houseD = evenDepths.length ? evenDepths[Math.floor(rng() * evenDepths.length)] : maxD;

  const offX = Math.floor((currentCols - houseW) / 2);
  const offY = Math.floor((currentRows - houseD) / 2);

  placedModules = [];

  let rooms, interiorWalls;
  if (houseType === 'Unlocked' || houseType === 'Trap') {
    const layout = generateRoomsLayout(houseW, houseD, targetRooms, rng);
    rooms = layout.rooms;
    interiorWalls = layout.interiorWalls;
  } else {
    rooms = [{ x: 0, y: 0, w: houseW, d: houseD }];
    interiorWalls = [];
  }

  rooms.forEach(r => {
    const cols = partitionLength(r.w);
    const rows = partitionLength(r.d);
    if (cols.length && rows.length) {
      let curY = offY + r.y;
      rows.forEach(rLen => {
        let curX = offX + r.x;
        cols.forEach(cLen => {
          const fMod = findFloorModBySize(cLen, rLen);
          if (fMod) {
            const isExact = (fMod.w === cLen && fMod.h === rLen) || (fMod.w === rLen && fMod.h === cLen);
            const rot = isExact ? 0 : 90;
            placedModules.push({
              uid: Date.now() + Math.random(),
              id: fMod.id,
              kind: 'floor',
              x: curX,
              y: curY,
              w: cLen,
              h: rLen,
              rot,
              color: fMod.color,
              short: isExact ? fMod.short : `${cLen}×${rLen}`
            });
          }
          curX += cLen;
        });
        curY += rLen;
      });
    }
  });

  function buildEdgeSpan(x1, y1, x2, y2, isExterior, allowDoor, extRot, forcePrefix = null, scope = null) {
    const isVert = (x1 === x2);
    const len = isVert ? Math.abs(y2 - y1) : Math.abs(x2 - x1);
    if (len < 2) return;

    const segments = partitionLength(len);
    if (!segments.length) return;

    const spanScope = scope || (isExterior ? 'exterior' : 'interior');

    let doorIdx = -1;
    if (allowDoor && !forcePrefix) {
      const valid = segments
        .map((s, i) => findEdgeModByLen('door', s, spanScope) ? i : -1)
        .filter(i => i !== -1);
      if (valid.length) doorIdx = valid[Math.floor(rng() * valid.length)];
    }

    let curX = Math.min(x1, x2);
    let curY = Math.min(y1, y2);

    segments.forEach((segLen, idx) => {
      let mod = null;
      if (forcePrefix) {
        mod = findEdgeModByLen(forcePrefix, segLen);
      } else if (idx === doorIdx) {
        mod = findEdgeModByLen('door', segLen, spanScope);
      } else if (houseType !== 'Blocked') {
        const winChance = isExterior ? 0.45 : 0.2;
        if (rng() < winChance) {
          mod = findEdgeModByLen('window', segLen, spanScope);
        }
      }
      if (!mod && !forcePrefix) mod = findEdgeModByLen('wall', segLen, spanScope);

      if (mod) {
        placedModules.push({
          uid: Date.now() + Math.random(),
          id: mod.id,
          kind: mod.kind,
          scope: mod.scope || spanScope,
          orient: isVert ? 'v' : 'h',
          x: offX + curX,
          y: offY + curY,
          len: segLen,
          rot: extRot,
          color: mod.color,
          short: mod.short
        });
      }

      if (isVert) curY += segLen;
      else curX += segLen;
    });
  }

  const topCuts = new Set([0, houseW]);
  const botCuts = new Set([0, houseW]);
  const leftCuts = new Set([0, houseD]);
  const rightCuts = new Set([0, houseD]);

  interiorWalls.forEach(w => {
    if (w.y1 === 0) topCuts.add(w.x1);
    if (w.y2 === 0) topCuts.add(w.x2);
    if (w.y1 === houseD) botCuts.add(w.x1);
    if (w.y2 === houseD) botCuts.add(w.x2);
    if (w.x1 === 0) leftCuts.add(w.y1);
    if (w.x2 === 0) leftCuts.add(w.y2);
    if (w.x1 === houseW) rightCuts.add(w.y1);
    if (w.x2 === houseW) rightCuts.add(w.y2);
  });

  const spans = [];
  const tPts = [...topCuts].sort((a, b) => a - b);
  for (let i = 0; i < tPts.length - 1; i++) spans.push([tPts[i], 0, tPts[i + 1], 0, 180]);

  const bPts = [...botCuts].sort((a, b) => a - b);
  for (let i = 0; i < bPts.length - 1; i++) spans.push([bPts[i], houseD, bPts[i + 1], houseD, 0]);

  const lPts = [...leftCuts].sort((a, b) => a - b);
  for (let i = 0; i < lPts.length - 1; i++) spans.push([0, lPts[i], 0, lPts[i + 1], 90]);

  const rPts = [...rightCuts].sort((a, b) => a - b);
  for (let i = 0; i < rPts.length - 1; i++) spans.push([houseW, rPts[i], houseW, rPts[i + 1], 270]);

  const validDoorSpans = spans
    .map((s, i) => (Math.abs(s[2] - s[0]) + Math.abs(s[3] - s[1]) >= 2 ? i : -1))
    .filter(i => i !== -1);

  const entranceIdx = (houseType !== 'Blocked' && validDoorSpans.length)
    ? validDoorSpans[Math.floor(rng() * validDoorSpans.length)]
    : -1;

  spans.forEach((s, idx) => {
    buildEdgeSpan(s[0], s[1], s[2], s[3], true, idx === entranceIdx, s[4], null, 'exterior');
  });

  interiorWalls.forEach((w, idx) => {
    const isVert = (w.x1 === w.x2);
    const cuts = new Set(isVert ? [w.y1, w.y2] : [w.x1, w.x2]);

    interiorWalls.forEach((o, j) => {
      if (idx === j) return;
      if (isVert && o.y1 === o.y2) {
        if (Math.min(o.x1, o.x2) <= w.x1 && w.x1 <= Math.max(o.x1, o.x2) &&
            Math.min(w.y1, w.y2) < o.y1 && o.y1 < Math.max(w.y1, w.y2)) {
          cuts.add(o.y1);
        }
      } else if (!isVert && o.x1 === o.x2) {
        if (Math.min(o.y1, o.y2) <= w.y1 && w.y1 <= Math.max(o.y1, o.y2) &&
            Math.min(w.x1, w.x2) < o.x1 && o.x1 < Math.max(w.x1, w.x2)) {
          cuts.add(o.x1);
        }
      }
    });

    const sorted = [...cuts].sort((a, b) => a - b);
    for (let k = 0; k < sorted.length - 1; k++) {
      if (isVert) {
        buildEdgeSpan(w.x1, sorted[k], w.x1, sorted[k + 1], false, w.hasDoor, 90, null, 'interior');
      } else {
        buildEdgeSpan(sorted[k], w.y1, sorted[k + 1], w.y1, false, w.hasDoor, 0, null, 'interior');
      }
    }
  });

  if (withFoundation) {
    buildEdgeSpan(0, 0, houseW, 0, true, false, 180, 'found');
    buildEdgeSpan(0, houseD, houseW, houseD, true, false, 0, 'found');
    buildEdgeSpan(0, 0, 0, houseD, true, false, 90, 'found');
    buildEdgeSpan(houseW, 0, houseW, houseD, true, false, 270, 'found');
  }

  renderModules();
}

const diceBtn = document.getElementById('diceBtn');
if (diceBtn) diceBtn.onclick = generateRandomHouse;

// ==========================================
// АККОРДЕОН, СЕТКА И ДВА РЕЖИМА ЛАСТИКА
// ==========================================

function buildAccordion() {
  paletteEl.innerHTML = '';

  moduleGroups.forEach(group => {
    const item = document.createElement('div');
    item.className = 'acc-item' + (group.openByDefault ? ' open' : '');

    const header = document.createElement('button');
    header.type = 'button';
    header.className = 'acc-header';
    header.innerHTML = `
      <span class="acc-title">
        <span class="acc-dot" style="background:${group.color}"></span>
        ${group.groupName}
      </span>
      <span class="acc-arrow">▼</span>
    `;
    header.onclick = () => item.classList.toggle('open');

    const body = document.createElement('div');
    body.className = 'acc-body';

    group.items.forEach(mod => {
      const btn = document.createElement('div');
      btn.className = 'tool' + (mod.id === selectedTool.id ? ' active' : '');
      btn.dataset.toolId = mod.id;

      const isEdge = isEdgeKind(mod.kind);
      const badgeW = isEdge ? Math.min(44, mod.len * 10) : Math.min(32, mod.w * 8);
      const badgeH = isEdge ? 8 : Math.min(24, mod.h * 8);
      const sizeText = isEdge ? `${mod.len} м (шов)` : `${mod.w}×${mod.h} м`;

      btn.innerHTML = `
        <div class="tool-left">
          <span class="shape-badge" style="width:${badgeW}px; height:${badgeH}px; background:${mod.color}"></span>
          <span>${mod.name}</span>
        </div>
        <span class="tool-size">${sizeText}</span>
      `;

      btn.onclick = () => {
        selectTool(mod);
        if (window.innerWidth <= 768) bottomSheet.classList.remove('open');
      };

      body.appendChild(btn);
    });

    item.appendChild(header);
    item.appendChild(body);
    paletteEl.appendChild(item);
  });

  const eraseGroup = document.createElement('div');
  eraseGroup.className = 'erase-group';

  const eraseClickBtn = document.createElement('button');
  eraseClickBtn.type = 'button';
  eraseClickBtn.className = 'erase-btn' + (selectedTool.id === 'erase_click' ? ' active' : '');
  eraseClickBtn.dataset.toolId = 'erase_click';
  eraseClickBtn.innerHTML = `<span>✕</span><span>Ластик (клик)</span>`;
  eraseClickBtn.onclick = () => {
    selectTool(ERASE_CLICK_TOOL);
    if (window.innerWidth <= 768) bottomSheet.classList.remove('open');
  };

  const eraseHoldBtn = document.createElement('button');
  eraseHoldBtn.type = 'button';
  eraseHoldBtn.className = 'erase-btn' + (selectedTool.id === 'erase_hold' ? ' active' : '');
  eraseHoldBtn.dataset.toolId = 'erase_hold';
  eraseHoldBtn.innerHTML = `<span>🧹</span><span>Ластик (зажатие)</span>`;
  eraseHoldBtn.onclick = () => {
    selectTool(ERASE_HOLD_TOOL);
    if (window.innerWidth <= 768) bottomSheet.classList.remove('open');
  };

  eraseGroup.appendChild(eraseClickBtn);
  eraseGroup.appendChild(eraseHoldBtn);
  paletteEl.appendChild(eraseGroup);
}

function selectTool(tool) {
  selectedTool = tool;
  document.querySelectorAll('.tool, .erase-btn').forEach(el => {
    el.classList.toggle('active', el.dataset.toolId === tool.id);
  });
  hidePreview();
  updateHUD();
}

function rotateBy(delta) {
  if (selectedTool.isErase) return;
  rotation = (rotation + delta + 360) % 360;
  updateHUD();
}

function updateHUD() {
  hudBlockName.textContent = selectedTool.name;
  hudBlockShape.classList.remove('dir-0', 'dir-90', 'dir-180', 'dir-270');

  if (selectedTool.isErase) {
    hudBlockShape.style.width = '24px';
    hudBlockShape.style.height = '24px';
    hudBlockShape.style.background = '#ef4444';
    hudBlockShape.textContent = selectedTool.eraseMode === 'hold' ? '🧹' : '✕';
    hudBlockAngle.textContent = selectedTool.eraseMode === 'hold' ? 'Зажми и веди' : 'Клик по детали';
    rotLeftBtn.disabled = true;
    rotRightBtn.disabled = true;
    return;
  }

  rotLeftBtn.disabled = false;
  rotRightBtn.disabled = false;
  hudBlockShape.style.background = selectedTool.color;
  hudBlockShape.textContent = selectedTool.short;
  hudBlockShape.classList.add(`dir-${rotation}`);

  if (selectedTool.kind === 'foundation_edge') {
    const isVert = (rotation === 90 || rotation === 270);
    const out = getFoundationOutward(rotation);
    hudBlockShape.style.width = isVert ? '14px' : `${Math.min(38, selectedTool.len * 9)}px`;
    hudBlockShape.style.height = isVert ? `${Math.min(38, selectedTool.len * 9)}px` : '14px';
    hudBlockAngle.textContent = `${rotation}° • ${out.label}`;
  } else if (selectedTool.kind === 'edge') {
    const isVert = (rotation === 90 || rotation === 270);
    hudBlockShape.style.width = isVert ? '12px' : `${Math.min(38, selectedTool.len * 9)}px`;
    hudBlockShape.style.height = isVert ? `${Math.min(38, selectedTool.len * 9)}px` : '12px';
    hudBlockAngle.textContent = `${rotation}° (${isVert ? 'верт. шов' : 'гориз. шов'})`;
  } else {
    const w = (rotation === 90 || rotation === 270) ? selectedTool.h : selectedTool.w;
    const h = (rotation === 90 || rotation === 270) ? selectedTool.w : selectedTool.h;
    hudBlockShape.style.width = `${Math.min(36, w * 9)}px`;
    hudBlockShape.style.height = `${Math.min(36, h * 9)}px`;
    hudBlockAngle.textContent = `${rotation}° (${w}×${h} м)`;
  }
}

rotLeftBtn.onclick = () => rotateBy(-90);
rotRightBtn.onclick = () => rotateBy(90);
document.getElementById('resetBtn').onclick = () => initGrid(false);
document.getElementById('exportBtn').onclick = exportJSON;
document.getElementById('importBtn').onclick = () => fileInput.click();
document.getElementById('catalogBtn').onclick = () => catalogInput.click();

fileInput.onchange = (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (ev) => {
    try {
      loadFromJSON(JSON.parse(ev.target.result));
    } catch (err) {
      alert('Ошибка чтения JSON чертежа!');
    }
    fileInput.value = '';
  };
  reader.readAsText(file);
};

catalogInput.onchange = (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (ev) => {
    try {
      applyCatalog(JSON.parse(ev.target.result));
    } catch (err) {
      alert('Ошибка чтения каталога Blender!');
    }
    catalogInput.value = '';
  };
  reader.readAsText(file);
};

document.addEventListener('keydown', e => {
  if (document.activeElement.tagName === 'INPUT') return;
  const k = e.key.toLowerCase();
  if (k === 'q') rotateBy(-90);
  if (k === 'e' || k === 'r') rotateBy(90);
});

document.addEventListener('mouseup', () => { isPointerDown = false; });
document.addEventListener('touchend', () => { isPointerDown = false; });

function fitGridToScreen() {
  const styles = getComputedStyle(workspaceEl);
  const padX = parseFloat(styles.paddingLeft) + parseFloat(styles.paddingRight);
  const padY = parseFloat(styles.paddingTop) + parseFloat(styles.paddingBottom);
  const availW = workspaceEl.clientWidth - padX - (currentCols + 1);
  const availH = workspaceEl.clientHeight - padY - (currentRows + 1);
  const rawSize = Math.floor(Math.min(availW / currentCols, availH / currentRows));
  cellSize = Math.max(12, Math.min(40, rawSize || 32));
  gridEl.style.setProperty('--cols', currentCols);
  gridEl.style.setProperty('--cell-size', `${cellSize}px`);
  renderModules();
}

window.addEventListener('resize', fitGridToScreen);

function initGrid(keepModules = false) {
  currentCols = Math.min(36, Math.max(6, parseInt(document.getElementById('gridW').value) || 14));
  currentRows = Math.min(36, Math.max(6, parseInt(document.getElementById('gridH').value) || 14));
  if (!keepModules) placedModules = [];
  gridEl.innerHTML = '';
  fitGridToScreen();

  for (let y = 0; y < currentRows; y++) {
    for (let x = 0; x < currentCols; x++) {
      const cell = document.createElement('div');
      cell.className = 'cell';
      cell.dataset.x = x;
      cell.dataset.y = y;

      cell.onmousedown = (e) => {
        if (e.button === 2) {
          removeNearestAtCoords(e.clientX, e.clientY);
          return;
        }
        isPointerDown = true;
        handleGridPointer(e);
      };

      cell.onmousemove = (e) => {
        if (isPointerDown && selectedTool.isErase && selectedTool.eraseMode === 'hold') {
          removeNearestAtCoords(e.clientX, e.clientY);
          return;
        }
        showPreviewFromEvent(e);
      };

      cell.oncontextmenu = (e) => {
        e.preventDefault();
      };

      cell.ontouchstart = (e) => {
        e.preventDefault();
        isPointerDown = true;
        if (e.touches.length) handleGridPointer(e.touches[0]);
      };

      gridEl.appendChild(cell);
    }
  }
  gridEl.onmouseleave = hidePreview;
}

gridEl.addEventListener('touchmove', (e) => {
  if (!isPointerDown) return;
  if (selectedTool.isErase && selectedTool.eraseMode === 'hold' && e.touches.length) {
    e.preventDefault();
    const touch = e.touches[0];
    removeNearestAtCoords(touch.clientX, touch.clientY);
  }
}, { passive: false });

function getGridCoords(clientX, clientY) {
  const rect = gridEl.getBoundingClientRect();
  const step = cellSize + 1;
  return {
    gx: (clientX - rect.left) / step,
    gy: (clientY - rect.top) / step
  };
}

function getSnapTarget(gx, gy, tool, rot) {
  if (isEdgeKind(tool.kind)) {
    const isVert = (rot === 90 || rot === 270);
    if (isVert) {
      return { kind: tool.kind, orient: 'v', x: Math.round(gx), y: Math.floor(gy), len: tool.len };
    }
    return { kind: tool.kind, orient: 'h', x: Math.floor(gx), y: Math.round(gy), len: tool.len };
  }
  const w = (rot === 90 || rot === 270) ? tool.h : tool.w;
  const h = (rot === 90 || rot === 270) ? tool.w : tool.h;
  return { kind: tool.kind, x: Math.floor(gx), y: Math.floor(gy), w, h };
}

function canPlaceTarget(target) {
  if (isEdgeKind(target.kind)) {
    const sameLayer = (m) => m.kind === target.kind;
    if (target.orient === 'h') {
      if (target.x < 0 || target.x + target.len > currentCols || target.y < 0 || target.y > currentRows) return false;
      return !placedModules.some(m =>
        sameLayer(m) && m.orient === 'h' && m.y === target.y &&
        target.x < m.x + m.len && target.x + target.len > m.x
      );
    } else {
      if (target.y < 0 || target.y + target.len > currentRows || target.x < 0 || target.x > currentCols) return false;
      return !placedModules.some(m =>
        sameLayer(m) && m.orient === 'v' && m.x === target.x &&
        target.y < m.y + m.len && target.y + target.len > m.y
      );
    }
  }
  if (target.x < 0 || target.y < 0 || target.x + target.w > currentCols || target.y + target.h > currentRows) {
    return false;
  }
  const isBaseLayer = (k) => k === 'floor';
  return !placedModules.some(m => {
    if (isEdgeKind(m.kind)) return false;
    if (isBaseLayer(target.kind) !== isBaseLayer(m.kind)) return false;
    return target.x < m.x + m.w && target.x + target.w > m.x &&
           target.y < m.y + m.h && target.y + target.h > m.y;
  });
}

function positionElement(el, item, rot) {
  const step = cellSize + 1;
  if (isEdgeKind(item.kind)) {
    const isFoundation = item.kind === 'foundation_edge';
    const thickness = Math.max(6, Math.round(step * (isFoundation ? 0.3 : 0.26)));

    let shiftX = 0;
    let shiftY = 0;
    if (isFoundation) {
      const out = getFoundationOutward(rot);
      shiftX = out.dx * (thickness * 0.5);
      shiftY = out.dy * (thickness * 0.5);
    }

    if (item.orient === 'h') {
      el.style.left = `${item.x * step + shiftX}px`;
      el.style.top = `${item.y * step - thickness / 2 + shiftY}px`;
      el.style.width = `${item.len * step - 1}px`;
      el.style.height = `${thickness}px`;
    } else {
      el.style.left = `${item.x * step - thickness / 2 + shiftX}px`;
      el.style.top = `${item.y * step + shiftY}px`;
      el.style.width = `${thickness}px`;
      el.style.height = `${item.len * step - 1}px`;
    }
  } else {
    el.style.left = `${item.x * step}px`;
    el.style.top = `${item.y * step}px`;
    el.style.width = `${item.w * step - 1}px`;
    el.style.height = `${item.h * step - 1}px`;
  }

  el.classList.remove('dir-0', 'dir-90', 'dir-180', 'dir-270');
  el.classList.add(`dir-${rot}`);
}

function getKindClass(kind, isPreview) {
  const prefix = isPreview ? 'preview-' : 'placed-';
  if (isEdgeKind(kind)) return prefix + 'edge';
  if (kind === 'floor') return prefix + 'floor';
  return prefix + 'object';
}

function showPreviewFromEvent(e) {
  if (selectedTool.isErase) {
    hidePreview();
    return;
  }
  const { gx, gy } = getGridCoords(e.clientX, e.clientY);
  const target = getSnapTarget(gx, gy, selectedTool, rotation);
  const valid = canPlaceTarget(target);
  if (!previewEl) {
    previewEl = document.createElement('div');
    gridEl.appendChild(previewEl);
  }
  previewEl.className = 'preview-module ' + getKindClass(target.kind, true);
  previewEl.style.background = selectedTool.color;
  previewEl.textContent = selectedTool.short;
  positionElement(previewEl, target, rotation);
  previewEl.classList.toggle('invalid', !valid);
}

function hidePreview() {
  if (previewEl) {
    previewEl.remove();
    previewEl = null;
  }
}

function handleGridPointer(pt) {
  if (selectedTool.isErase) {
    removeNearestAtCoords(pt.clientX, pt.clientY);
    return;
  }
  const { gx, gy } = getGridCoords(pt.clientX, pt.clientY);
  const target = getSnapTarget(gx, gy, selectedTool, rotation);
  if (!canPlaceTarget(target)) return;
  placedModules.push({
    uid: Date.now() + Math.random(),
    id: selectedTool.id,
    kind: target.kind,
    scope: selectedTool.scope || null,
    orient: target.orient || null,
    x: target.x,
    y: target.y,
    w: target.w || null,
    h: target.h || null,
    len: target.len || null,
    rot: rotation,
    color: selectedTool.color,
    short: selectedTool.short
  });
  renderModules();
}

function removeNearestAtCoords(clientX, clientY) {
  const { gx, gy } = getGridCoords(clientX, clientY);

  for (let i = placedModules.length - 1; i >= 0; i--) {
    const m = placedModules[i];
    if (!isEdgeKind(m.kind)) continue;

    if (m.kind === 'foundation_edge') {
      const out = getFoundationOutward(m.rot);
      const centerX = m.x + out.dx * 0.15;
      const centerY = m.y + out.dy * 0.15;

      if (m.orient === 'h' && Math.abs(gy - centerY) <= 0.25 && gx >= m.x && gx <= m.x + m.len) {
        placedModules.splice(i, 1);
        renderModules();
        return;
      }
      if (m.orient === 'v' && Math.abs(gx - centerX) <= 0.25 && gy >= m.y && gy <= m.y + m.len) {
        placedModules.splice(i, 1);
        renderModules();
        return;
      }
    } else {
      if (m.orient === 'h' && Math.abs(gy - m.y) <= 0.3 && gx >= m.x && gx <= m.x + m.len) {
        placedModules.splice(i, 1);
        renderModules();
        return;
      }
      if (m.orient === 'v' && Math.abs(gx - m.x) <= 0.3 && gy >= m.y && gy <= m.y + m.len) {
        placedModules.splice(i, 1);
        renderModules();
        return;
      }
    }
  }

  const cx = Math.floor(gx);
  const cy = Math.floor(gy);

  for (let i = placedModules.length - 1; i >= 0; i--) {
    const m = placedModules[i];
    if ((m.kind === 'stairs' || m.kind === 'prop') && cx >= m.x && cx < m.x + m.w && cy >= m.y && cy < m.y + m.h) {
      placedModules.splice(i, 1);
      renderModules();
      return;
    }
  }

  for (let i = placedModules.length - 1; i >= 0; i--) {
    const m = placedModules[i];
    if ((m.kind === 'floor' || m.kind === 'foundation') && cx >= m.x && cx < m.x + m.w && cy >= m.y && cy < m.y + m.h) {
      placedModules.splice(i, 1);
      renderModules();
      return;
    }
  }
}

function renderModules() {
  gridEl.querySelectorAll('.placed-module').forEach(el => el.remove());
  placedModules.forEach(m => {
    const el = document.createElement('div');
    el.className = 'placed-module ' + getKindClass(m.kind, false);
    el.style.background = m.color;
    el.textContent = m.short;
    positionElement(el, m, m.rot);
    gridEl.appendChild(el);
  });
}

function exportJSON() {
  const houseType = document.getElementById('houseType').value;
  const payload = {
    house_type: houseType,
    snap_mode: 'edge_seams',
    width: currentCols,
    height: currentRows,
    modules: placedModules.map(m => ({
      module: m.id,
      kind: m.kind,
      scope: m.scope || null,
      x: m.x,
      y: m.y,
      width: isEdgeKind(m.kind) ? (m.orient === 'h' ? m.len : 0) : m.w,
      height: isEdgeKind(m.kind) ? (m.orient === 'v' ? m.len : 0) : m.h,
      length: m.len || null,
      rot: m.rot
    }))
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `house_${houseType.toLowerCase()}_${Date.now()}.json`;
  a.click();
}

function loadFromJSON(data) {
  if (data.house_type) document.getElementById('houseType').value = data.house_type;
  if (data.width) document.getElementById('gridW').value = data.width;
  if (data.height) document.getElementById('gridH').value = data.height;

  const catalog = getAllModules();
  placedModules = [];

  (data.modules || []).forEach(item => {
    const def = catalog.find(m => m.id === item.module);
    const rot = (item.rot || 0) % 360;
    const isFoundName = (item.module || '').toLowerCase().startsWith('found');
    let kind = item.kind || (def ? def.kind : (isFoundName ? 'foundation_edge' : 'floor'));

    if (kind === 'foundation' && def && isEdgeKind(def.kind)) {
      kind = def.kind;
    }

    let scope = item.scope || (def ? def.scope : null);
    if (!scope && ['Walls', 'Windows', 'Doors'].includes(def?.group)) {
      scope = /\.001$|^I_/i.test(item.module || '') ? 'interior' : 'exterior';
    }

    if (isEdgeKind(kind)) {
      const len = item.length || (def ? def.len : Math.max(item.width || 2, item.height || 2));
      const orient = (rot === 90 || rot === 270) ? 'v' : 'h';
      placedModules.push({
        uid: Date.now() + Math.random(),
        id: item.module,
        kind,
        scope: scope || null,
        orient,
        x: item.x,
        y: item.y,
        len,
        rot,
        color: def ? def.color : (kind === 'foundation_edge' ? '#dc2626' : '#64748b'),
        short: def ? def.short : item.module.slice(0, 4)
      });
    } else {
      let w, h;
      if (item.width && item.height) {
        w = item.width;
        h = item.height;
      } else {
        const baseW = def ? def.w : 1;
        const baseH = def ? def.h : 1;
        w = (rot === 90 || rot === 270) ? baseH : baseW;
        h = (rot === 90 || rot === 270) ? baseW : baseH;
      }
      placedModules.push({
        uid: Date.now() + Math.random(),
        id: item.module,
        kind,
        x: item.x,
        y: item.y,
        w,
        h,
        rot,
        color: def ? def.color : (kind === 'foundation' ? '#dc2626' : '#10b981'),
        short: def ? def.short : item.module.slice(0, 4)
      });
    }
  });

  initGrid(true);
}

function applyCatalog(catalogData) {
  if (!catalogData || !Array.isArray(catalogData.items) || !catalogData.items.length) return;

  const grouped = {};
  catalogData.items.forEach(raw => {
    const baseGroup = raw.group || 'Props';
    let scope = raw.scope || null;

    if (!scope && ['Walls', 'Windows', 'Doors'].includes(baseGroup)) {
      const idStr = (raw.id || raw.name || '').toLowerCase();
      scope = (idStr.includes('.001') || idStr.startsWith('i_')) ? 'interior' : 'exterior';
    }

    let groupKey = baseGroup;
    if (scope && ['Walls', 'Windows', 'Doors'].includes(baseGroup)) {
      groupKey = `${baseGroup}_${scope}`;
    }

    if (!grouped[groupKey]) {
      const st = GROUP_STYLES[groupKey] || GROUP_STYLES[baseGroup] || { title: groupKey, color: '#8b5cf6' };
      grouped[groupKey] = {
        groupName: st.title,
        color: st.color,
        openByDefault: baseGroup === 'Walls' && scope !== 'interior',
        items: []
      };
    }

    const st = GROUP_STYLES[groupKey] || GROUP_STYLES[baseGroup] || { color: '#8b5cf6' };
    const shortLabel = raw.name.replace(/[^A-Z0-9×x]/gi, '').slice(0, 4) || 'MOD';

    let kind = raw.kind || 'prop';
    let len = raw.len || 2;
    if (kind === 'foundation') {
      kind = 'foundation_edge';
      len = Math.max(2, Math.round(Math.max(raw.w || 2, raw.h || 2)));
    }

    grouped[groupKey].items.push({
      id: raw.id || raw.name,
      name: raw.name,
      kind,
      scope: scope || null,
      len,
      w: Math.max(1, Math.round(raw.w || 1)),
      h: Math.max(1, Math.round(raw.h || 1)),
      color: st.color,
      short: shortLabel
    });
  });

  moduleGroups = Object.values(grouped);
  if (moduleGroups.length && moduleGroups[0].items.length) {
    selectedTool = moduleGroups[0].items[0];
  }
  buildAccordion();
  updateHUD();
}

async function tryAutoLoadLocalFiles() {
  const catalogPaths = ['modules/kitbash_catalog.json', 'kitbash_catalog.json'];
  for (const path of catalogPaths) {
    try {
      const res = await fetch(path, { cache: 'no-store' });
      if (res.ok) {
        applyCatalog(await res.json());
        break;
      }
    } catch (e) {}
  }
  const schemaPaths = ['modules/schema.json', 'schema.json'];
  for (const path of schemaPaths) {
    try {
      const res = await fetch(path, { cache: 'no-store' });
      if (res.ok) {
        loadFromJSON(await res.json());
        break;
      }
    } catch (e) {}
  }
}

function boot() {
  buildAccordion();
  updateHUD();
  initGrid();
  tryAutoLoadLocalFiles();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}