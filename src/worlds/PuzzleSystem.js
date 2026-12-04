const distance = (a, b) => Math.hypot((a.x + (a.w ?? 0) / 2) - b.x, (a.y + (a.h ?? 0) / 2) - b.y);
const BOOLEAN_DEVICE_TYPES = new Set(['toggle', 'activate', 'plate', 'receiver']);
const defaultDeviceState = device => device.initial ?? (BOOLEAN_DEVICE_TYPES.has(device.type) ? false : 0);
const validState = (device, value) => {
  if (BOOLEAN_DEVICE_TYPES.has(device.type)) return typeof value === 'boolean';
  if (device.pushable && value === -1) return true;
  const limit = device.type === 'rotate' ? 4 : device.type === 'polarity' ? 3 : device.positions ?? device.stops?.length ?? 3;
  return Number.isInteger(value) && value >= 0 && value < limit;
};

function drawMagneticCoil(ctx, polarity, time) {
  const active = polarity === 1 || polarity === 2;
  const color = polarity === 1 ? '#77dfff' : polarity === 2 ? '#ffb36b' : '#9aafbd';
  const sign = polarity === 1 ? '+' : polarity === 2 ? '−' : '○';
  ctx.save();
  ctx.shadowColor = color;
  ctx.shadowBlur = active ? 18 : 6;
  ctx.strokeStyle = color;
  ctx.fillStyle = 'rgba(24,43,61,.9)';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(0, 0, 21, -Math.PI * 0.78, Math.PI * 0.78);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, 0, 21, Math.PI * 0.22, Math.PI * 0.78);
  ctx.stroke();
  ctx.fillStyle = active ? 'rgba(105,205,245,.2)' : 'rgba(150,175,190,.12)';
  ctx.beginPath();
  ctx.arc(0, 0, 14, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = color;
  ctx.font = 'bold 17px system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(sign, 0, 1);
  ctx.globalAlpha = active ? 0.85 : 0.35;
  for (let index = 0; index < 3; index += 1) {
    const angle = time / 650 + index * Math.PI * 2 / 3;
    ctx.beginPath();
    ctx.arc(Math.cos(angle) * 29, Math.sin(angle) * 29, 2.4, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

function drawMagneticRelic(ctx, active, time) {
  const glow = active ? '#9fe5ff' : '#8799a6';
  ctx.save();
  ctx.shadowColor = glow;
  ctx.shadowBlur = active ? 13 : 4;
  ctx.fillStyle = '#526879';
  ctx.strokeStyle = glow;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.rect(-22, -15, 44, 30);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = '#d8e6ed';
  ctx.fillRect(-12, -5, 24, 10);
  ctx.fillStyle = '#43586a';
  for (const x of [-15, 15]) {
    ctx.beginPath();
    ctx.arc(x, 0, 2.3, 0, Math.PI * 2);
    ctx.fill();
  }
  if (active) {
    ctx.globalAlpha = 0.8;
    ctx.strokeStyle = '#c9f3ff';
    ctx.lineWidth = 1.5;
    const pulse = 3 + Math.sin(time / 160) * 1.5;
    ctx.beginPath();
    ctx.arc(0, 0, 27 + pulse, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();
}

function drawResonantCrystal(ctx, active, time) {
  const glow = active ? '#d2b7ff' : '#83c8e8';
  ctx.save();
  ctx.shadowColor = glow;
  ctx.shadowBlur = active ? 24 : 10;
  ctx.fillStyle = 'rgba(106,145,194,.55)';
  ctx.strokeStyle = glow;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-20, 13);
  ctx.lineTo(-13, -16);
  ctx.lineTo(-2, -27);
  ctx.lineTo(15, -12);
  ctx.lineTo(21, 14);
  ctx.lineTo(0, 25);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.strokeStyle = '#eff2ff';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(-13, -16);
  ctx.lineTo(0, 25);
  ctx.lineTo(15, -12);
  ctx.moveTo(-13, -16);
  ctx.lineTo(15, -12);
  ctx.stroke();
  ctx.globalAlpha = 0.8;
  ctx.fillStyle = '#e9e1ff';
  ctx.beginPath();
  ctx.arc(Math.sin(time / 300) * 3, -2, 3, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawCoralBloom(ctx, item, active, time) {
  const palette = {
    'outer-bud': ['#ffb0ac', '#ffe4ba'],
    'shell-organism': ['#f4c77c', '#fff0bd'],
    'nursery-bud': ['#8ee8c5', '#d8fff0'],
    'reef-anemone': ['#d3a8ff', '#f4e3ff'],
    'gate-bud': ['#ff9b8a', '#ffe0b0']
  }[item.id] ?? ['#f3bf83', '#fff0bd'];
  const [main, highlight] = palette;
  const sway = Math.sin(time / 570 + item.x * 0.01) * 2.2;
  const open = active ? 1 : 0.48;

  ctx.save();
  ctx.shadowColor = main;
  ctx.shadowBlur = active ? 20 : 8;

  ctx.fillStyle = '#385d67';
  ctx.strokeStyle = '#a8d7ce';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.ellipse(0, 22, 24, 7, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  ctx.strokeStyle = active ? main : '#b5c6b6';
  ctx.lineWidth = 4;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(0, 20);
  ctx.bezierCurveTo(-5 + sway, 9, 4 + sway, -1, 0, -13);
  ctx.moveTo(0, 9);
  ctx.quadraticCurveTo(-17, 1, -20 + sway, -10);
  ctx.moveTo(1, 5);
  ctx.quadraticCurveTo(17, -2, 20 + sway, -13);
  ctx.stroke();

  for (let petal = 0; petal < 5; petal += 1) {
    const angle = petal * Math.PI * 2 / 5 - Math.PI / 2 + sway * 0.012;
    const spread = 8 + open * 13;
    const x = Math.cos(angle) * spread;
    const y = Math.sin(angle) * spread - 13;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle + Math.PI / 2);
    ctx.fillStyle = main;
    ctx.strokeStyle = highlight;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, 10);
    ctx.bezierCurveTo(-11, 1, -8, -12, 0, -15);
    ctx.bezierCurveTo(8, -12, 11, 1, 0, 10);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  ctx.fillStyle = highlight;
  ctx.beginPath();
  ctx.arc(0, -13, active ? 7 : 5, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#f3ffff';
  ctx.beginPath();
  ctx.arc(-2, -15, 2.2, 0, Math.PI * 2);
  ctx.fill();

  for (const [x, y] of [[-25, -5], [25, -12], [-14, -29], [16, -32]]) {
    ctx.globalAlpha = active ? 0.92 : 0.58;
    ctx.fillStyle = highlight;
    ctx.beginPath();
    ctx.arc(x, y + Math.sin(time / 380 + x) * 2, 2.6, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

function drawAnemone(ctx, item, active, time) {
  const palette = {
    'blue-anemone': ['#63d9ff', '#d8f8ff'],
    'crosscurrent-anemone': ['#79e5c4', '#e3fff1'],
    'hollow-anemone': ['#b99aff', '#f0e5ff']
  }[item.id] ?? ['#ffd27d', '#fff4cc'];
  const [main, highlight] = palette;
  const sway = Math.sin(time / 350 + item.x * 0.004) * 0.09;

  ctx.save();
  ctx.shadowColor = main;
  ctx.shadowBlur = active ? 23 : 10;
  ctx.strokeStyle = active ? highlight : 'rgba(177,210,225,.72)';
  ctx.lineWidth = 2;
  ctx.globalAlpha = active ? 0.85 : 0.42;
  ctx.beginPath();
  ctx.arc(0, 0, 29 + Math.sin(time / 260) * 1.6, 0, Math.PI * 2);
  ctx.stroke();
  ctx.globalAlpha = 1;

  for (let arm = 0; arm < 8; arm += 1) {
    const angle = arm * Math.PI / 4 + sway;
    const innerX = Math.cos(angle) * 10;
    const innerY = Math.sin(angle) * 10;
    const outerX = Math.cos(angle) * 30;
    const outerY = Math.sin(angle) * 30;
    const bend = Math.sin(time / 280 + arm * 1.6) * 5;
    ctx.strokeStyle = arm % 2 ? highlight : main;
    ctx.lineWidth = arm % 2 ? 3 : 4;
    ctx.beginPath();
    ctx.moveTo(innerX, innerY);
    ctx.bezierCurveTo(
      innerX + Math.cos(angle + Math.PI / 2) * bend,
      innerY + Math.sin(angle + Math.PI / 2) * bend,
      outerX - Math.cos(angle) * 9 + bend,
      outerY - Math.sin(angle) * 9,
      outerX, outerY
    );
    ctx.stroke();
    ctx.fillStyle = highlight;
    ctx.beginPath();
    ctx.arc(outerX, outerY, active ? 3 : 2, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.fillStyle = active ? main : '#657f9b';
  ctx.strokeStyle = highlight;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.ellipse(0, 0, 14, 17, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = highlight;
  ctx.beginPath();
  ctx.ellipse(-4, -5, 4, 6, -0.3, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawGardenLantern(ctx, active, time) {
  const glow = active ? '#ffe49a' : '#93a8b7';
  ctx.save();
  ctx.shadowColor = glow;
  ctx.shadowBlur = active ? 26 : 9;
  ctx.strokeStyle = glow;
  ctx.fillStyle = active ? 'rgba(255,215,132,.3)' : 'rgba(146,169,186,.14)';
  ctx.lineWidth = 3;

  ctx.beginPath();
  ctx.moveTo(0, -30);
  ctx.lineTo(0, -23);
  ctx.moveTo(-12, -22);
  ctx.quadraticCurveTo(0, -31, 12, -22);
  ctx.lineTo(17, -14);
  ctx.lineTo(13, 17);
  ctx.quadraticCurveTo(0, 29, -13, 17);
  ctx.lineTo(-17, -14);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(-11, -9);
  ctx.quadraticCurveTo(0, -18, 11, -9);
  ctx.lineTo(8, 11);
  ctx.quadraticCurveTo(0, 18, -8, 11);
  ctx.closePath();
  ctx.fillStyle = active ? '#fff1b7' : '#8197a8';
  ctx.fill();

  ctx.strokeStyle = glow;
  ctx.lineWidth = 2;
  for (let ray = 0; ray < 8; ray += 1) {
    const angle = ray * Math.PI / 4 + time / 1800;
    const inner = 23, outer = active ? 38 : 30;
    ctx.beginPath();
    ctx.moveTo(Math.cos(angle) * inner, Math.sin(angle) * inner);
    ctx.lineTo(Math.cos(angle) * outer, Math.sin(angle) * outer);
    ctx.stroke();
  }
  ctx.restore();
}

function drawReefHeart(ctx, item, active, time) {
  const palette = {
    'tide-heart': ['#63d9ff', '#d6f8ff'],
    'glow-heart': ['#ff86c5', '#ffe0f0'],
    'root-heart': ['#8de6a8', '#e2ffe8']
  }[item.id] ?? ['#ff8aaf', '#ffe4ee'];
  const [main, highlight] = palette;
  const beat = 1 + Math.sin(time / (active ? 210 : 520)) * (active ? 0.045 : 0.018);

  ctx.save();
  ctx.scale(beat, beat);
  ctx.shadowColor = main;
  ctx.shadowBlur = active ? 27 : 10;
  ctx.strokeStyle = highlight;
  ctx.lineWidth = 2;
  ctx.globalAlpha = active ? 0.62 : 0.3;
  ctx.beginPath();
  ctx.ellipse(0, -5, 36, 38, 0, 0, Math.PI * 2);
  ctx.stroke();
  ctx.globalAlpha = 1;

  ctx.fillStyle = active ? main : '#596d82';
  ctx.strokeStyle = highlight;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(0, 24);
  ctx.bezierCurveTo(-9, 16, -29, 1, -27, -13);
  ctx.bezierCurveTo(-25, -30, -5, -34, 0, -17);
  ctx.bezierCurveTo(6, -34, 25, -30, 27, -13);
  ctx.bezierCurveTo(29, 1, 9, 16, 0, 24);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  ctx.globalAlpha = active ? 0.9 : 0.5;
  ctx.strokeStyle = highlight;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(0, 15);
  ctx.lineTo(0, -12);
  ctx.moveTo(0, -1);
  ctx.lineTo(-13, -12);
  ctx.moveTo(0, 2);
  ctx.lineTo(14, -11);
  ctx.stroke();

  ctx.fillStyle = highlight;
  for (const [x, y, radius] of [[-35, -22, 2.6], [34, -18, 2], [0, -39, 2.5]]) {
    ctx.beginPath();
    ctx.arc(x, y + Math.sin(time / 300 + x) * 2, radius, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}


function drawBubbleGeyser(ctx, active, time) {
  const glow = active ? '#8df4df' : '#9db9c4';
  ctx.save();
  ctx.shadowColor = glow;
  ctx.shadowBlur = active ? 25 : 8;
  ctx.fillStyle = active ? 'rgba(92,231,207,.32)' : 'rgba(110,151,164,.18)';
  ctx.strokeStyle = glow;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.ellipse(0, 17, 29, 10, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(-20, 12);
  ctx.quadraticCurveTo(-15, -3, -9, -10);
  ctx.quadraticCurveTo(0, -19, 9, -10);
  ctx.quadraticCurveTo(15, -3, 20, 12);
  ctx.stroke();
  for (let index = 0; index < 5; index += 1) {
    const x = Math.sin(time / 330 + index * 1.7) * (8 + index * 3);
    const y = 8 - ((time / 8 + index * 23) % 42);
    ctx.globalAlpha = active ? 0.9 : 0.45;
    ctx.fillStyle = index % 2 ? '#d9fff8' : glow;
    ctx.beginPath();
    ctx.arc(x, y, 3 + index % 2, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
  ctx.restore();
}

function drawPearlShell(ctx, active, time) {
  const shell = active ? '#f5c88c' : '#8e9ba8';
  const rim = active ? '#fff0c8' : '#c1d0d7';
  ctx.save();
  ctx.shadowColor = active ? '#ffe4a8' : '#8fc4d2';
  ctx.shadowBlur = active ? 22 : 8;
  ctx.fillStyle = shell;
  ctx.strokeStyle = rim;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-29, 10);
  ctx.quadraticCurveTo(-35, -20, -13, -25);
  ctx.quadraticCurveTo(0, -31, 13, -25);
  ctx.quadraticCurveTo(35, -20, 29, 10);
  ctx.quadraticCurveTo(0, 31, -29, 10);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.lineWidth = 2;
  for (const rib of [-18, -9, 0, 9, 18]) {
    ctx.beginPath();
    ctx.moveTo(rib * 0.45, -21);
    ctx.quadraticCurveTo(rib * 0.8, 1, rib, 17);
    ctx.stroke();
  }
  ctx.fillStyle = active ? '#f9fff3' : '#d2e5e8';
  ctx.beginPath();
  ctx.arc(0, -4 + Math.sin(time / 380) * 1.5, 8, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawTempleMirror(ctx, state, active, time) {
  const angles = [0, -Math.PI / 4, -Math.PI / 2, Math.PI / 4];
  const angle = angles[((state ?? 0) % 4 + 4) % 4];
  const glow = active ? '#fff0a8' : '#9db7c7';
  ctx.save();
  ctx.shadowColor = glow; ctx.shadowBlur = active ? 20 : 8;
  ctx.fillStyle = '#5c5144'; ctx.strokeStyle = '#d9c69a'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.ellipse(0, 19, 25, 8, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#8d7a5a'; ctx.fillRect(-6, 8, 12, 12);
  ctx.save(); ctx.rotate(angle);
  ctx.fillStyle = active ? '#d9fbff' : '#8298a7'; ctx.strokeStyle = glow; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(-18, -18); ctx.lineTo(18, -18); ctx.lineTo(18, 18); ctx.lineTo(-18, 18); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(-11, 12); ctx.lineTo(12, -12); ctx.stroke();
  ctx.restore();
  ctx.strokeStyle = active ? '#fff5c9' : '#9bb1bd'; ctx.lineWidth = 2; ctx.globalAlpha = 0.8;
  ctx.beginPath();
  ctx.arc(0, 0, 31 + Math.sin(time / 300) * 1.5, -Math.PI * 0.8, -Math.PI * 0.2);
  ctx.moveTo(-20, 25); ctx.quadraticCurveTo(0, 32, 20, 25);
  ctx.stroke(); ctx.restore();
}

function drawRuinPrism(ctx, active, time) {
  const glow = active ? '#fff0a5' : '#9db7c7';
  ctx.save(); ctx.shadowColor = glow; ctx.shadowBlur = active ? 23 : 8;
  ctx.fillStyle = active ? 'rgba(255,235,156,.34)' : 'rgba(130,160,180,.2)';
  ctx.strokeStyle = glow; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(0, -27); ctx.lineTo(19, -5); ctx.lineTo(12, 24); ctx.lineTo(-12, 24); ctx.lineTo(-19, -5); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.strokeStyle = '#f7ffff'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(0, -23); ctx.lineTo(0, 19); ctx.moveTo(-14, -5); ctx.lineTo(14, -5); ctx.stroke();
  if (active) for (let ray = 0; ray < 4; ray += 1) {
    const angle = ray * Math.PI / 2 + time / 1600;
    ctx.beginPath(); ctx.moveTo(Math.cos(angle) * 25, Math.sin(angle) * 25); ctx.lineTo(Math.cos(angle) * 35, Math.sin(angle) * 35); ctx.stroke();
  }
  ctx.restore();
}

function drawSluiceGate(ctx, active, time) {
  ctx.save(); ctx.shadowColor = active ? '#76e5d6' : '#b4c6cf'; ctx.shadowBlur = active ? 18 : 7;
  ctx.fillStyle = '#566c78'; ctx.strokeStyle = active ? '#8df4df' : '#d1dce0'; ctx.lineWidth = 3;
  ctx.fillRect(-21, -20, 7, 42); ctx.fillRect(14, -20, 7, 42); ctx.strokeRect(-21, -20, 42, 42);
  ctx.fillStyle = active ? '#6acdbb' : '#9caeb8';
  ctx.fillRect(-12, active ? -14 : -4, 24, 24); ctx.strokeRect(-12, active ? -14 : -4, 24, 24);
  ctx.strokeStyle = '#d8fbff'; ctx.lineWidth = 2;
  for (let wave = 0; wave < 3; wave += 1) {
    const y = 17 + wave * 5 + Math.sin(time / 260 + wave) * 1.5;
    ctx.beginPath(); ctx.moveTo(-15, y); ctx.quadraticCurveTo(0, y - 4, 15, y); ctx.stroke();
  }
  ctx.restore();
}

function drawPressureValve(ctx, active, time) {
  ctx.save();
  const glow = active ? '#8ef0d2' : '#c1d0d5';
  ctx.shadowColor = glow; ctx.shadowBlur = active ? 20 : 8;
  ctx.strokeStyle = glow; ctx.fillStyle = active ? 'rgba(84,222,184,.24)' : 'rgba(157,181,194,.18)'; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.arc(0, 0, 20, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.lineWidth = 4; ctx.lineCap = 'round';
  for (let spoke = 0; spoke < 4; spoke += 1) {
    const angle = spoke * Math.PI / 2 + (active ? time / 1200 : 0);
    ctx.beginPath(); ctx.moveTo(Math.cos(angle) * 5, Math.sin(angle) * 5); ctx.lineTo(Math.cos(angle) * 17, Math.sin(angle) * 17); ctx.stroke();
  }
  ctx.fillStyle = glow; ctx.beginPath(); ctx.arc(0, 0, 5, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function drawStoneWeight(ctx, active) {
  ctx.save(); ctx.shadowColor = active ? '#ffe4a0' : '#a9bec9'; ctx.shadowBlur = active ? 18 : 7;
  ctx.fillStyle = active ? '#8e9d9a' : '#687985'; ctx.strokeStyle = active ? '#f5e1ab' : '#c3d2d8'; ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-22, -13); ctx.lineTo(-11, -21); ctx.lineTo(13, -19); ctx.lineTo(23, -8);
  ctx.lineTo(20, 15); ctx.lineTo(7, 21); ctx.lineTo(-17, 18); ctx.lineTo(-23, 5); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.strokeStyle = '#dce8e7'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(-7, -13); ctx.lineTo(1, -3); ctx.lineTo(-5, 7); ctx.moveTo(1, -3); ctx.lineTo(12, -9); ctx.stroke();
  ctx.restore();
}

function drawPressureCradle(ctx, active) {
  ctx.save(); ctx.shadowColor = active ? '#8df4c7' : '#a9bfce'; ctx.shadowBlur = active ? 22 : 6;
  ctx.fillStyle = active ? 'rgba(93,232,177,.35)' : 'rgba(139,165,180,.2)';
  ctx.strokeStyle = active ? '#a8ffda' : '#a9bfce'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(-36, -7); ctx.lineTo(-26, 13); ctx.lineTo(26, 13); ctx.lineTo(36, -7); ctx.stroke();
  ctx.beginPath(); ctx.ellipse(0, 1, 21, 8, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.restore();
}

/** Runtime for data-authored, world-space environmental puzzles. */
export class PuzzleSystem {
  constructor(events = null) {
    this.events = events;
    this.config = null;
    this.devices = [];
    this.states = new Map();
    this.objectPositions = new Map();
    this.schools = [];
    this.companions = [];
    this.nearbyCompanion = null;
    this.sequenceProgress = 0;
    this.completed = false;
    this.bossWindowMs = 0;
    this.phaseTimes = new Map();
    this.interactHeld = new Map();
    this.sonarHeld = new Map();
    this.nearby = null;
    this.elapsedMs = 0;
    this.echoTraces = [];
  }

  start(config = null) {
    this.config = config;
    this.elapsedMs = 0;
    this.echoTraces = [];
    this.devices = (config?.devices ?? []).map(item => ({ ...item, revealMs: 0, pulseMs: 0 }));
    this.states = new Map(this.devices.map(item => [item.id, defaultDeviceState(item)]));
    this.deviceById = new Map(this.devices.map(item => [item.id, item]));
    this.objectPositions = new Map(this.devices.filter(item => item.pushable).map(item => [item.id, { x: item.x, y: item.y }]));
    this.schools = (config?.schools ?? []).map(school => ({ ...school }));
    const companionIds = new Set();
    const companionDefinitions = config?.companions ?? [];
    if (!Array.isArray(companionDefinitions) || companionDefinitions.length > 4 || companionDefinitions.some(companion => {
      const invalid = !companion || typeof companion !== 'object' || !companion.id || companionIds.has(companion.id) ||
        !Number.isFinite(companion.x) || !Number.isFinite(companion.y) ||
        !Number.isFinite(companion.speed) || companion.speed <= 0 || companion.speed > 260 ||
        !Number.isFinite(companion.followDistance ?? 92) || (companion.followDistance ?? 92) < 20 || (companion.followDistance ?? 92) > 220 ||
        !Number.isFinite(companion.commandRadius ?? 100) || (companion.commandRadius ?? 100) < 40 || (companion.commandRadius ?? 100) > 180 ||
        !Number.isFinite(companion.recoverDistance ?? 1200) || (companion.recoverDistance ?? 1200) < 300 || (companion.recoverDistance ?? 1200) > 3000 ||
        !companion.bounds || !['minX','maxX','minY','maxY'].every(key => Number.isFinite(companion.bounds[key])) ||
        companion.bounds.minX > companion.bounds.maxX || companion.bounds.minY > companion.bounds.maxY ||
        companion.bounds.minX > companion.x || companion.bounds.maxX < companion.x || companion.bounds.minY > companion.y || companion.bounds.maxY < companion.y ||
        !Array.isArray(companion.tasks) || companion.tasks.length > 8 || companion.tasks.some(task => {
          const target = task && this.deviceById.get(task.deviceId);
          return !target || target.type !== 'activate' || target.external || !task.deviceId ||
            (config?.sequence ?? []).includes(task.deviceId) ||
            (task.range != null && (!Number.isFinite(task.range) || task.range < 20 || task.range > 120));
        }) ||
        (companion.recovery != null && (!Number.isFinite(companion.recovery.x) || !Number.isFinite(companion.recovery.y) ||
          companion.recovery.x < companion.bounds.minX || companion.recovery.x > companion.bounds.maxX ||
          companion.recovery.y < companion.bounds.minY || companion.recovery.y > companion.bounds.maxY));
      if (!invalid) companionIds.add(companion.id);
      return invalid;
    })) throw new TypeError('Invalid companion definition');
    this.companions = companionDefinitions.map(companion => ({ ...companion, mode: 'follow', taskIndex: 0, x: companion.x, y: companion.y, recovery: { x: companion.recovery?.x ?? companion.x, y: companion.recovery?.y ?? companion.y } }));
    this.nearbyCompanion = null;
    this.sequenceProgress = 0;
    this.completed = !config;
    this.bossWindowMs = 0;
    const phases = config?.phases ?? [];
    if (new Set(phases.map(phase => phase.id)).size !== phases.length || phases.some(phase => !phase.id || !Number.isFinite(phase.periodMs) || phase.periodMs <= 0 || !Number.isFinite(phase.activeMs) || phase.activeMs < 0 || phase.activeMs > phase.periodMs || (phase.offsetMs != null && !Number.isFinite(phase.offsetMs)))) {
      throw new TypeError('Invalid puzzle phase definition');
    }
    const currents = config?.currents ?? [];
    if (!Array.isArray(currents) || currents.some(current =>
      current.surfMultiplier != null &&
      (!Number.isFinite(current.surfMultiplier) || current.surfMultiplier < 1 ||
        current.surfMultiplier > 1.4 || Math.hypot(current.vx ?? 0, current.vy ?? 0) <= 0)
    )) {
      throw new TypeError('Invalid current surfing definition');
    }
    this.phaseTimes = new Map(phases.map(phase => [phase.id, ((phase.offsetMs ?? 0) % phase.periodMs + phase.periodMs) % phase.periodMs]));
    this.plateOccupancy = new Map();
    this.plateHoldTimes = new Map(this.devices.filter(item => item.type === 'plate').map(item => [item.id, 0]));
    const deviceById = this.deviceById;
    for (const plate of this.devices.filter(item => item.type === 'plate')) {
      const linkedIds = plate.linkedObjects ?? (plate.linkedObject ? [plate.linkedObject] : []);
      if ((plate.linkedObject && plate.linkedObjects) ||
          (plate.linkedObjects != null && !Array.isArray(plate.linkedObjects)) ||
          new Set(linkedIds).size !== linkedIds.length ||
          linkedIds.some(id => !deviceById.get(id)?.pushable) ||
          (plate.requiredCount != null && (!Number.isInteger(plate.requiredCount) || plate.requiredCount < 1 || plate.requiredCount > 8)) ||
          (plate.acceptPlayer != null && typeof plate.acceptPlayer !== 'boolean') ||
          (plate.acceptPushable != null && typeof plate.acceptPushable !== 'boolean') ||
          (plate.acceptedTags != null && (!Array.isArray(plate.acceptedTags) || plate.acceptedTags.some(tag => typeof tag !== 'string' || !tag))) ||
          (plate.holdMs != null && (!Number.isFinite(plate.holdMs) || plate.holdMs < 0 || plate.holdMs > 10000))) {
        throw new TypeError(`Invalid pressure plate definition: ${plate.id}`);
      }
    }

    const magneticFields = config?.magneticFields ?? [];
    const fieldIds = new Set();
    if (!Array.isArray(magneticFields) || magneticFields.some(field => {
      const controller = field && deviceById.get(field.controllerDeviceId);
      const objectIds = field?.objectIds;
      const invalid = !field || typeof field !== 'object' ||
        !field.id || fieldIds.has(field.id) ||
        !controller || controller.type !== 'polarity' ||
        !Number.isFinite(field.x) || !Number.isFinite(field.y) ||
        !Number.isFinite(field.radius) || field.radius <= 0 || field.radius > 2000 ||
        !Number.isFinite(field.strength) || field.strength <= 0 || field.strength > 500 ||
        !Array.isArray(objectIds) || objectIds.length === 0 ||
        new Set(objectIds).size !== objectIds.length ||
        objectIds.some(id => {
          const object = deviceById.get(id);
          return !object?.pushable || object.magnetic !== true;
        }) ||
        (field.when?.deviceId && !deviceById.has(field.when.deviceId)) ||
        (field.when?.phaseId && !(config?.phases ?? []).some(phase => phase.id === field.when.phaseId));
      if (!invalid) fieldIds.add(field.id);
      return invalid;
    })) {
      throw new TypeError('Invalid magnetic field definition');
    }
    if (this.devices.some(item =>
      item.type === 'polarity' &&
      (!Number.isInteger(this.states.get(item.id)) || this.states.get(item.id) < 0 || this.states.get(item.id) > 2)
    )) {
      throw new TypeError('Invalid magnetic polarity state');
    }
    if (magneticFields.some(field =>
      field.stopRadius != null &&
      (!Number.isFinite(field.stopRadius) || field.stopRadius < 0 || field.stopRadius >= field.radius)
    )) {
      throw new TypeError('Invalid magnetic field stop radius');
    }
    this.magneticFields = magneticFields;

    const acousticSurfaces = config?.echoSurfaces ?? [];
    const surfaceIds = new Set();
    if (!Array.isArray(acousticSurfaces) || acousticSurfaces.length > 64 || acousticSurfaces.some(surface => {
      const invalid = !surface || typeof surface !== 'object' ||
        !surface.id || surfaceIds.has(surface.id) ||
        !['stone', 'hollow', 'absorbing'].includes(surface.material) ||
        !Number.isFinite(surface.x) || !Number.isFinite(surface.y) ||
        !Number.isFinite(surface.w) || surface.w <= 0 ||
        !Number.isFinite(surface.h) || surface.h <= 0;
      if (!invalid) surfaceIds.add(surface.id);
      return invalid;
    })) throw new TypeError('Invalid acoustic surface definition');

    const echoRelays = config?.echoRelays ?? [];
    const relayIds = new Set();
    if (!Array.isArray(echoRelays) || echoRelays.length > 16 || echoRelays.some(relay => {
      const target = relay && deviceById.get(relay.deviceId);
      const invalid = !relay || typeof relay !== 'object' ||
        !relay.id || relayIds.has(relay.id) ||
        !target?.pushable || target.resonant !== true ||
        !Array.isArray(relay.receiverIds) || relay.receiverIds.length === 0 || relay.receiverIds.length > 8 ||
        new Set(relay.receiverIds).size !== relay.receiverIds.length ||
        relay.receiverIds.some(id => !deviceById.has(id)) ||
        (relay.range != null && (!Number.isFinite(relay.range) || relay.range <= 0 || relay.range > 1200));
      if (!invalid) relayIds.add(relay.id);
      return invalid;
    })) throw new TypeError('Invalid echo relay definition');
    this.echoSurfaces = acousticSurfaces;
    this.echoRelays = echoRelays;

    this.interactHeld.clear();
    this.sonarHeld.clear();
    this.nearby = null;
    this.#refreshCompletion(false);
  }

  isComplete() { return !this.config || this.completed; }

  /** Update a non-interactable device whose state is supplied by another world simulation. */
  setExternalState(deviceId, value) {
    const device = this.devices.find(item => item.id === deviceId && item.external);
    if (!device || typeof value !== 'boolean') return false;
    if (this.states.get(deviceId) === value) return true;
    this.states.set(deviceId, value);
    this.#refreshCompletion(true);
    return true;
  }

  isBossVulnerable() { return !this.config?.bossWeakness || this.bossWindowMs > 0; }

  getProgress() {
    if (!this.config) return { solved: 0, total: 0 };
    const required = this.config.required ?? [];
    return { solved: required.filter(item => this.states.get(item.deviceId) === item.value).length, total: required.length };
  }

  update(dt, actors = []) {
    if (!this.config) return;
    this.bossWindowMs = Math.max(0, this.bossWindowMs - dt * 1000);
    for (const phase of this.config.phases ?? []) {
      const elapsed = this.phaseTimes.get(phase.id) ?? 0;
      this.phaseTimes.set(phase.id, (elapsed + dt * 1000) % phase.periodMs);
    }
    this.elapsedMs += dt * 1000;
    this.echoTraces = this.echoTraces.map(trace => ({ ...trace, remainingMs: trace.remainingMs - dt * 1000 })).filter(trace => trace.remainingMs > 0);
    for (const item of this.devices) {
      item.revealMs = Math.max(0, item.revealMs - dt * 1000);
      item.pulseMs = Math.max(0, (item.pulseMs ?? 0) - dt * 1000);
    }
    this.nearby = null;
    this.nearbyCompanion = null;
    for (const actor of actors) {
      const player = actor.player, input = actor.input, index = actor.index ?? 0;
      if (!player || !input) continue;
      const companion = this.#nearestCompanion(player);
      if (companion) this.nearbyCompanion = companion;
      const candidate = companion ? null : this.#nearest(player);
      if (candidate) {
        const d = distance({ x: player.x, y: player.y, w: player.width, h: player.height }, this.#position(candidate));
        const currentD = this.nearby ? distance({ x: player.x, y: player.y, w: player.width, h: player.height }, this.#position(this.nearby)) : Infinity;
        if (d < currentD) this.nearby = candidate;
      }
      const held = Boolean(input.isDown?.('interact') ?? input.interact);
      const wasHeld = this.interactHeld.get(index) ?? false;
      if (!this.completed && held && !wasHeld) {
        if (companion) this.#commandCompanion(companion, index);
        else this.#interact(player);
      }
      this.interactHeld.set(index, held);
      const sonar = Boolean(input.isDown?.('sonar') ?? input.sonar);
      const sonarWasHeld = this.sonarHeld.get(index) ?? false;
      if (sonar && !sonarWasHeld) this.#pulseSonar(player);
      this.sonarHeld.set(index, sonar);
    }
    this.#updateSchools(dt, actors);
    this.#updateCompanions(dt, actors);
    this.#moveObjects(dt, actors);
    this.#applyCurrents(dt, actors);
    this.#applyMagneticFields(dt);
    this.#updatePressurePlates(actors, dt);
    this.#refreshCompletion(true);
  }

  #position(item) { return this.objectPositions.get(item.id) ?? item.stops?.[this.states.get(item.id)] ?? { x: item.x, y: item.y }; }
  #visible(item) { return !item.hidden || item.revealMs > 0 || this.states.get(item.id) === true; }

  #phaseActive(id) {
    const phase = this.config?.phases?.find(item => item.id === id);
    return Boolean(phase && (this.phaseTimes.get(id) ?? 0) < phase.activeMs);
  }

  #conditionMet(condition) {
    if (!condition) return true;
    if (condition.phaseId) return this.#phaseActive(condition.phaseId) === (condition.active ?? true);
    return this.states.get(condition.deviceId) === condition.value;
  }

  #nearest(player) {
    let best = null, bestDistance = Infinity;
    for (const item of this.devices) {
      if (item.type === 'plate' || item.external || !this.#visible(item)) continue;
      const d = distance({ x: player.x, y: player.y, w: player.width, h: player.height }, this.#position(item));
      if (d <= (this.config.interactionRadius ?? 112) && d < bestDistance) { best = item; bestDistance = d; }
    }
    return best;
  }

  #nearestCompanion(player) {
    let best = null, bestDistance = Infinity;
    for (const companion of this.companions) {
      const d = Math.hypot(player.x + player.width / 2 - companion.x, player.y + player.height / 2 - companion.y);
      if (d <= (companion.commandRadius ?? 100) && d < bestDistance) { best = companion; bestDistance = d; }
    }
    return best;
  }

  #commandCompanion(companion, actorIndex) {
    const modes = ['follow', 'wait', 'assist'];
    companion.mode = modes[(modes.indexOf(companion.mode) + 1) % modes.length];
    companion.ownerIndex = actorIndex;
    if (companion.mode === 'wait') { companion.waitX = companion.x; companion.waitY = companion.y; }
    this.events?.emit?.('puzzle.companionCommand', { puzzleId: this.config.id, companionId: companion.id, mode: companion.mode, actorIndex });
  }

  #updateCompanions(dt, actors) {
    for (const companion of this.companions) {
      const owner = actors.find(actor => actor.index === companion.ownerIndex && actor.player) ?? actors.find(actor => actor.player);
      const player = owner?.player;
      if (!player) continue;
      const separation = Math.hypot(player.x + player.width / 2 - companion.x, player.y + player.height / 2 - companion.y);
      if (separation > (companion.recoverDistance ?? 1200)) {
        companion.x = companion.recovery.x; companion.y = companion.recovery.y;
        companion.mode = 'follow'; companion.taskIndex = 0;
        this.events?.emit?.('puzzle.companionRecovered', { puzzleId: this.config.id, companionId: companion.id });
      }
      let target = null;
      if (companion.mode === 'follow') {
        const facing = player.facing ?? (player.vx < 0 ? -1 : 1);
        target = { x: player.x + player.width / 2 - facing * (companion.followDistance ?? 92), y: player.y + player.height / 2 + (companion.followHeight ?? -18) };
      } else if (companion.mode === 'wait') target = { x: companion.waitX ?? companion.x, y: companion.waitY ?? companion.y };
      else if (companion.mode === 'assist') {
        while (companion.taskIndex < companion.tasks.length && this.states.get(companion.tasks[companion.taskIndex].deviceId) === true) companion.taskIndex += 1;
        const task = companion.tasks[companion.taskIndex];
        if (!task) { companion.mode = 'follow'; continue; }
        const device = this.deviceById.get(task.deviceId), position = this.#position(device);
        target = { x: position.x, y: position.y };
        if (Math.hypot(target.x - companion.x, target.y - companion.y) <= (task.range ?? 44) && !this.#unmetRequirement(device) && (!device.requiresSequence || this.sequenceProgress >= (this.config.sequence?.length ?? 0))) {
          this.states.set(device.id, true); device.pulseMs = 1250;
          this.events?.emit?.('puzzle.deviceChanged', { puzzleId: this.config.id, deviceId: device.id, state: true, source: 'companion' });
          this.#refreshCompletion(true); companion.taskIndex += 1;
          if (companion.taskIndex >= companion.tasks.length) companion.mode = 'follow';
        }
      }
      if (!target) continue;
      target.x = Math.max(companion.bounds.minX, Math.min(companion.bounds.maxX, target.x));
      target.y = Math.max(companion.bounds.minY, Math.min(companion.bounds.maxY, target.y));
      const dx = target.x - companion.x, dy = target.y - companion.y, length = Math.hypot(dx, dy);
      const step = companion.speed * Math.max(0, Math.min(dt, 0.1));
      if (length <= step || length < 1) { companion.x = target.x; companion.y = target.y; }
      else { companion.x += dx / length * step; companion.y += dy / length * step; }
    }
  }

  #unmetRequirement(item) {
    return (item.requiresDevices ?? []).find(requirement =>
      this.states.get(requirement.deviceId) !== requirement.value
    );
  }

  #interact(player) {
    if (this.completed) return;
    const item = this.#nearest(player);
    this.nearby = item;
    if (!item) return;
    const unmetRequirement = this.#unmetRequirement(item);
    if (unmetRequirement) {
      this.events?.emit?.('puzzle.hint', {
        puzzleId: this.config.id,
        deviceId: item.id,
        requiredDeviceId: unmetRequirement.deviceId,
        message: item.blockedHint ?? 'Restore the connected mechanism first.'
      });
      return;
    }
    if (item.pushable) {
      this.events?.emit?.('puzzle.hint', { puzzleId: this.config.id, deviceId: item.id, message: 'Swim into the stone to push it.' });
      return;
    }
    if (item.requiresSequence && this.sequenceProgress < (this.config.sequence?.length ?? 0)) {
      this.events?.emit?.('puzzle.hint', { puzzleId: this.config.id, message: 'Follow the garden sequence first.' });
      return;
    }
    const order = this.config.sequence ?? [];
    if (order.includes(item.id)) {
      const expected = order[this.sequenceProgress];
      if (item.id !== expected) {
        this.sequenceProgress = 0;
        for (const id of order) this.states.set(id, false);
        this.events?.emit?.('puzzle.sequenceReset', { puzzleId: this.config.id, deviceId: item.id });
        return;
      }
      this.sequenceProgress += 1;
      this.states.set(item.id, true);
    } else if (item.type === 'toggle') this.states.set(item.id, !this.states.get(item.id));
    else if (item.type === 'activate') this.states.set(item.id, true);
    else if (item.type === 'polarity') this.states.set(item.id, (this.states.get(item.id) + 1) % 3);
    else if (item.type === 'rotate') this.states.set(item.id, (this.states.get(item.id) + 1) % 4);
    else if (item.type === 'move') this.states.set(item.id, (this.states.get(item.id) + 1) % (item.positions ?? item.stops?.length ?? 3));
    item.pulseMs = 1250;
    this.events?.emit?.('puzzle.deviceChanged', { puzzleId: this.config.id, deviceId: item.id, state: this.states.get(item.id) });
    this.#refreshCompletion(true);
  }

  #pulseSonar(player) {
    const range = this.config.sonarRange ?? 680;
    let revealed = 0;
    let bossWindowOpened = false;
    if (this.completed && this.config.bossWeakness) {
      this.bossWindowMs = this.config.bossWeakness.windowMs ?? 1800;
      bossWindowOpened = true;
      this.events?.emit?.('boss.weakpointExposed', { puzzleId: this.config.id, windowMs: this.bossWindowMs, label: this.config.bossWeakness.label ?? 'Weak point exposed' });
    }
    const origin = { x: player.x + player.width / 2, y: player.y + player.height / 2 };
    for (const item of this.devices) {
      if (!item.hidden || distance({ x: player.x, y: player.y, w: player.width, h: player.height }, this.#position(item)) > range ||
          this.#echoBlocked(origin, this.#position(item), null)) continue;
      item.revealMs = 4200;
      revealed += 1;
    }
    let echoes = 0, relayed = 0;
    const surfaces = [...(this.echoSurfaces ?? [])].sort((a, b) =>
      Math.hypot(a.x + a.w / 2 - origin.x, a.y + a.h / 2 - origin.y) -
      Math.hypot(b.x + b.w / 2 - origin.x, b.y + b.h / 2 - origin.y));
    for (const surface of surfaces) {
      const target = { x: surface.x + surface.w / 2, y: surface.y + surface.h / 2 };
      if (Math.hypot(target.x - origin.x, target.y - origin.y) > range ||
          this.#echoBlocked(origin, target, surface.id)) continue;
      const signature = surface.material === 'hollow' ? 'ring' : surface.material === 'absorbing' ? 'damped' : 'sharp';
      this.echoTraces.push({ x1: origin.x, y1: origin.y, x2: target.x, y2: target.y, signature, remainingMs: surface.material === 'hollow' ? 1800 : 1050 });
      echoes += 1;
    }
    for (const relay of this.echoRelays ?? []) {
      const relayDevice = this.deviceById.get(relay.deviceId);
      const relayPosition = this.#position(relayDevice);
      if (Math.hypot(relayPosition.x - origin.x, relayPosition.y - origin.y) > (relay.range ?? range) ||
          this.#echoBlocked(origin, relayPosition, null)) continue;
      for (const receiverId of relay.receiverIds) {
        const receiver = this.deviceById.get(receiverId);
        const target = this.#position(receiver);
        if (Math.hypot(target.x - relayPosition.x, target.y - relayPosition.y) > (relay.range ?? range) ||
            this.#echoBlocked(relayPosition, target, null)) continue;
        receiver.revealMs = 4200;
        this.echoTraces.push({ x1: relayPosition.x, y1: relayPosition.y, x2: target.x, y2: target.y, signature: 'relay', remainingMs: 2200 });
        relayed += 1;
      }
    }
    if (this.echoTraces.length > 256) this.echoTraces.splice(0, this.echoTraces.length - 256);
    this.events?.emit?.('puzzle.sonar', { puzzleId: this.config.id, x: origin.x, y: origin.y, revealed, echoes, relayed, bossWindowOpened });
  }

  #echoBlocked(from, to, targetId = null) {
    for (const surface of this.echoSurfaces ?? []) {
      if (surface.id === targetId || surface.blocksEcho === false) continue;
      if (surface.material !== 'absorbing' && surface.blocksEcho !== true) continue;
      const left = surface.x, right = surface.x + surface.w, top = surface.y, bottom = surface.y + surface.h;
      const dx = to.x - from.x, dy = to.y - from.y;
      let t0 = 0, t1 = 1, blocked = false;
      for (const [p, q] of [[-dx, from.x - left], [dx, right - from.x], [-dy, from.y - top], [dy, bottom - from.y]]) {
        if (p === 0) { if (q < 0) blocked = true; continue; }
        const t = q / p;
        if (p < 0) t0 = Math.max(t0, t);
        else t1 = Math.min(t1, t);
      }
      if (!blocked && t0 <= t1 && t0 <= 1 && t1 >= 0) return true;
    }
    return false;
  }

  #updateSchools(dt, actors = []) {
    for (const school of this.schools) {
      const followPlayer = school.followPlayerAfterDevice &&
        this.states.get(school.followPlayerAfterDevice) === true;
      let target = null;
      if (followPlayer) {
        const player = actors.find(actor => actor.player)?.player;
        if (!player) continue;
        const facing = player.facing ?? (player.vx < 0 ? -1 : 1);
        target = {
          x: player.x + player.width / 2 - facing * (school.followDistance ?? 105),
          y: player.y + player.height / 2 + (school.followHeight ?? -12)
        };
        school.following = true;
      } else if (school.route?.length) {
        let routeIndex = this.sequenceProgress;
        if (school.routeDevices?.length) {
          const nextDeviceIndex = school.routeDevices.findIndex(deviceId => {
            const device = this.devices.find(item => item.id === deviceId);
            const expected = device && (device.type === 'rotate' || device.type === 'move')
              ? (device.target ?? 1)
              : true;
            return this.states.get(deviceId) !== expected;
          });
          routeIndex = nextDeviceIndex < 0 ? school.route.length - 1 : nextDeviceIndex;
        }
        target = school.route[Math.min(routeIndex, school.route.length - 1)];
        school.following = false;
      } else {
        school.following = false;
        continue;
      }
      const dx = target.x - school.x, dy = target.y - school.y, length = Math.hypot(dx, dy);
      const step = (followPlayer ? (school.followSpeed ?? school.speed ?? 210) : (school.speed ?? 115)) * dt;
      if (length <= step || length < 1) { school.x = target.x; school.y = target.y; }
      else { school.x += dx / length * step; school.y += dy / length * step; }
    }
  }

  #moveObjects(dt, actors) {
    for (const item of this.devices.filter(device => device.pushable)) {
      const position = this.objectPositions.get(item.id);
      const width = item.w ?? 48, height = item.h ?? 38;
      for (const actor of actors) {
        const player = actor.player;
        if (!player || Math.abs(player.vx) < 1 && Math.abs(player.vy) < 1) continue;
        const touching = player.x < position.x + width / 2 && player.x + player.width > position.x - width / 2 &&
          player.y < position.y + height / 2 && player.y + player.height > position.y - height / 2;
        if (!touching || this.#unmetRequirement(item)) continue;
        const bounds = item.bounds ?? { minX: item.x - 280, maxX: item.x + 420, minY: item.y - 100, maxY: item.y + 100 };
        position.x = Math.max(bounds.minX, Math.min(bounds.maxX, position.x + Math.max(-180, Math.min(180, player.vx * 0.55)) * dt));
        position.y = Math.max(bounds.minY, Math.min(bounds.maxY, position.y + Math.max(-150, Math.min(150, player.vy * 0.45)) * dt));
        this.#syncObjectState(item);
      }
    }
  }

  #syncObjectState(item) {
    if (!item.stops?.length) return;
    const position = this.objectPositions.get(item.id);
    let nearest = -1, best = item.snapRadius ?? 34;
    item.stops.forEach((stop, index) => {
      const d = Math.hypot(position.x - stop.x, position.y - stop.y);
      if (d <= best) { best = d; nearest = index; }
    });
    this.states.set(item.id, nearest);
  }

  #applyCurrents(dt, actors) {
    // Flow is derived every frame, so leaving a zone or changing a valve cannot
    // leave a stale surfing bonus on a player.
    for (const actor of actors) {
      const player = actor.player;
      if (!player) continue;
      player.currentFlowX = 0;
      player.currentFlowY = 0;
      player.currentSurfMultiplier = 1;
    }

    for (const current of this.config.currents ?? []) {
      if (!this.#conditionMet(current.when)) continue;
      for (const actor of actors) {
        const player = actor.player;
        if (!player) continue;
        const overlaps = player.x < current.x + current.w && player.x + player.width > current.x &&
          player.y < current.y + current.h && player.y + player.height > current.y;
        if (!overlaps) continue;
        player.vx = Math.max(-300, Math.min(300, player.vx + (current.vx ?? 0) * dt));
        player.vy = Math.max(-260, Math.min(260, player.vy + (current.vy ?? 0) * dt));
        if (current.surfMultiplier > 1) {
          player.currentFlowX += current.vx ?? 0;
          player.currentFlowY += current.vy ?? 0;
          player.currentSurfMultiplier = Math.max(player.currentSurfMultiplier, current.surfMultiplier);
        }
      }
      for (const item of this.devices.filter(device => device.pushable)) {
        if (this.#unmetRequirement(item)) continue;
        const position = this.objectPositions.get(item.id), width = item.w ?? 48, height = item.h ?? 38;
        const overlaps = position.x + width / 2 > current.x && position.x - width / 2 < current.x + current.w &&
          position.y + height / 2 > current.y && position.y - height / 2 < current.y + current.h;
        if (!overlaps) continue;
        const bounds = item.bounds ?? { minX: item.x - 280, maxX: item.x + 420, minY: item.y - 100, maxY: item.y + 100 };
        position.x = Math.max(bounds.minX, Math.min(bounds.maxX, position.x + (current.vx ?? 0) * dt));
        position.y = Math.max(bounds.minY, Math.min(bounds.maxY, position.y + (current.vy ?? 0) * dt));
        this.#syncObjectState(item);
      }
    }
  }

  #applyMagneticFields(dt) {
    for (const field of this.magneticFields ?? []) {
      if (!this.#conditionMet(field.when)) continue;
      const polarity = this.states.get(field.controllerDeviceId);
      if (polarity !== 1 && polarity !== 2) continue;

      for (const id of field.objectIds) {
        const item = this.deviceById.get(id);
        if (!item || this.#unmetRequirement(item)) continue;
        const position = this.objectPositions.get(id);
        if (!position) continue;

        const dx = position.x - field.x;
        const dy = position.y - field.y;
        const distanceToField = Math.hypot(dx, dy);
        if (distanceToField <= 1 || distanceToField >= field.radius) continue;

        const falloff = 1 - distanceToField / field.radius;
        const travel = field.strength * falloff * dt;
        const direction = polarity === 1 ? -1 : 1;
        const amount = polarity === 1
          ? Math.min(travel, Math.max(0, distanceToField - (field.stopRadius ?? 18)))
          : travel;
        if (amount <= 0) continue;

        const bounds = item.bounds ?? {
          minX: item.x - 280, maxX: item.x + 420,
          minY: item.y - 100, maxY: item.y + 100
        };
        position.x = Math.max(bounds.minX, Math.min(bounds.maxX, position.x + dx / distanceToField * amount * direction));
        position.y = Math.max(bounds.minY, Math.min(bounds.maxY, position.y + dy / distanceToField * amount * direction));
        this.#syncObjectState(item);
      }
    }
  }

  #updatePressurePlates(actors, dt) {
    for (const plate of this.devices.filter(item => item.type === 'plate')) {
      const platePosition = this.#position(plate), width = plate.w ?? 84, height = plate.h ?? 28;
      const left = platePosition.x - width / 2, top = platePosition.y - height / 2;
      const linkedIds = plate.linkedObjects ?? (plate.linkedObject ? [plate.linkedObject] : null);
      const acceptedTags = plate.acceptedTags ? new Set(plate.acceptedTags) : null;
      const occupants = [];
      if (plate.acceptPushable !== false) {
        for (const item of this.devices.filter(device => device.pushable)) {
          if (linkedIds && !linkedIds.includes(item.id)) continue;
          if (acceptedTags && !item.tags?.some(tag => acceptedTags.has(tag))) continue;
          const position = this.objectPositions.get(item.id), objectWidth = item.w ?? 48, objectHeight = item.h ?? 38;
          if (position.x + objectWidth / 2 > left && position.x - objectWidth / 2 < left + width &&
              position.y + objectHeight / 2 > top && position.y - objectHeight / 2 < top + height) occupants.push(`object:${item.id}`);
        }
      }
      if (plate.acceptPlayer) {
        actors.forEach(({ player, index = 0 }) => {
          if (player && player.x < left + width && player.x + player.width > left &&
              player.y < top + height && player.y + player.height > top) occupants.push(`player:${index}`);
        });
      }
      const requiredCount = plate.requiredCount ?? 1;
      const occupied = occupants.length >= requiredCount;
      const holdMs = plate.holdMs ?? 0;
      const elapsed = occupied ? Math.min(holdMs, (this.plateHoldTimes.get(plate.id) ?? 0) + dt * 1000) : 0;
      this.plateHoldTimes.set(plate.id, elapsed);
      this.plateOccupancy.set(plate.id, { count: occupants.length, required: requiredCount, elapsedMs: elapsed, holdMs });
      this.states.set(plate.id, occupied && elapsed >= holdMs);
    }
  }

  #refreshCompletion(emit) {
    if (!this.config) { this.completed = true; return; }
    const next = (this.config.required ?? []).every(item => this.states.get(item.deviceId) === item.value);
    if (next && !this.completed && emit) this.events?.emit?.('puzzle.completed', { puzzleId: this.config.id });
    this.completed = next;
  }

  serialize() {
    if (!this.config) return null;
    return { id: this.config.id, states: Object.fromEntries(this.states), objects: Object.fromEntries([...this.objectPositions].map(([id, position]) => [id, { ...position }])), phases: Object.fromEntries(this.phaseTimes), plateHoldTimes: Object.fromEntries(this.plateHoldTimes), companions: Object.fromEntries(this.companions.map(companion => [companion.id, { x: companion.x, y: companion.y, mode: companion.mode, taskIndex: companion.taskIndex, ownerIndex: companion.ownerIndex ?? 0, waitX: companion.waitX ?? companion.x, waitY: companion.waitY ?? companion.y }])), sequenceProgress: this.sequenceProgress, completed: this.completed };
  }

  validateSnapshot(snapshot) {
    if (!this.config || !snapshot || snapshot.id !== this.config.id || !snapshot.states || typeof snapshot.states !== 'object' ||
        !Number.isInteger(snapshot.sequenceProgress) || snapshot.sequenceProgress < 0 ||
        snapshot.sequenceProgress > (this.config.sequence?.length ?? 0) || typeof snapshot.completed !== 'boolean') {
      throw new TypeError('Invalid saved puzzle state');
    }
    const expected = new Map(this.devices.map(item => [item.id, item]));
    const keys = Object.keys(snapshot.states);
    const missing = [...expected.keys()].filter(id => !Object.hasOwn(snapshot.states, id));
    if (keys.some(id => !expected.has(id) || !validState(expected.get(id), snapshot.states[id])) ||
        missing.some(id => !expected.get(id).external && !expected.get(id).optionalOnRestore)) {
      throw new TypeError('Saved puzzle devices do not match the active level');
    }
    const phaseDefinitions = this.config.phases ?? [];
    const phaseKeys = Object.keys(snapshot.phases ?? {});
    if ((phaseDefinitions.length && (!snapshot.phases || typeof snapshot.phases !== 'object' || phaseKeys.length !== phaseDefinitions.length)) ||
        phaseDefinitions.some(phase => !Number.isFinite(snapshot.phases?.[phase.id]) || snapshot.phases[phase.id] < 0 || snapshot.phases[phase.id] >= phase.periodMs) ||
        (!phaseDefinitions.length && phaseKeys.length > 0)) throw new TypeError('Saved puzzle phases do not match the active level');
    const pushables = this.devices.filter(item => item.pushable);
    const objectKeys = Object.keys(snapshot.objects ?? {});
    if (!snapshot.objects || typeof snapshot.objects !== 'object' ||
        objectKeys.some(id => !pushables.some(item => item.id === id)) ||
        pushables.some(item => {
          const position = snapshot.objects[item.id];
          if (!position) return !item.optionalOnRestore;
          const bounds = item.bounds ?? { minX: item.x - 280, maxX: item.x + 420, minY: item.y - 100, maxY: item.y + 100 };
          return !Number.isFinite(position.x) || !Number.isFinite(position.y) ||
            position.x < bounds.minX || position.x > bounds.maxX ||
            position.y < bounds.minY || position.y > bounds.maxY;
        })) throw new TypeError('Saved movable puzzle objects do not match the active level');
    const plates = this.devices.filter(item => item.type === 'plate');
    const holdTimes = snapshot.plateHoldTimes;
    const holdTimeKeys = Object.keys(holdTimes ?? {});
    if (holdTimes != null && (typeof holdTimes !== 'object' || Array.isArray(holdTimes) ||
        holdTimeKeys.some(id => !plates.some(plate => plate.id === id)) ||
        plates.some(plate => {
          const elapsed = holdTimes[plate.id];
          if (elapsed == null) return !plate.optionalOnRestore;
          return !Number.isFinite(elapsed) || elapsed < 0 || elapsed > (plate.holdMs ?? 0);
        }))) {
      throw new TypeError('Saved pressure plate timers do not match the active level');
    }
    if (holdTimes != null && plates.some(plate =>
      snapshot.states[plate.id] === true && (holdTimes[plate.id] ?? 0) < (plate.holdMs ?? 0)
    )) {
      throw new TypeError('Saved pressure plate activation is inconsistent with its dwell timer');
    }
    const companionData = snapshot.companions ?? {};
    if (typeof companionData !== 'object' || Array.isArray(companionData) || Object.keys(companionData).some(id => !this.companions.some(companion => companion.id === id)) || this.companions.some(companion => {
      const saved = companionData[companion.id];
      if (!saved) return false;
      return !Number.isFinite(saved.x) || !Number.isFinite(saved.y) || !['follow','wait','assist'].includes(saved.mode) ||
        !Number.isInteger(saved.taskIndex) || saved.taskIndex < 0 || saved.taskIndex > companion.tasks.length ||
        !Number.isInteger(saved.ownerIndex ?? 0) || (saved.ownerIndex ?? 0) < 0 || (saved.ownerIndex ?? 0) > 1 ||
        saved.x < companion.bounds.minX || saved.x > companion.bounds.maxX || saved.y < companion.bounds.minY || saved.y > companion.bounds.maxY ||
        !Number.isFinite(saved.waitX ?? saved.x) || !Number.isFinite(saved.waitY ?? saved.y) ||
        (saved.waitX ?? saved.x) < companion.bounds.minX || (saved.waitX ?? saved.x) > companion.bounds.maxX ||
        (saved.waitY ?? saved.y) < companion.bounds.minY || (saved.waitY ?? saved.y) > companion.bounds.maxY;
    })) throw new TypeError('Saved companion states do not match the active level');
    const solved = (this.config.required ?? []).every(item => {
      if (!missing.includes(item.deviceId)) return snapshot.states[item.deviceId] === item.value;
      const missingDevice = expected.get(item.deviceId);
      return missingDevice?.external === true || snapshot.completed === true;
    });
    if (snapshot.completed !== solved) throw new TypeError('Saved puzzle completion state is inconsistent');
    const order = this.config.sequence ?? [];
    if (order.some((id, index) => snapshot.states[id] !== (index < snapshot.sequenceProgress))) {
      throw new TypeError('Saved puzzle sequence state is inconsistent');
    }
    return true;
  }

  restore(snapshot) {
    this.validateSnapshot(snapshot);
    this.states = new Map(this.devices.map(item => [item.id,
      Object.hasOwn(snapshot.states, item.id) ? snapshot.states[item.id] : defaultDeviceState(item)
    ]));
    this.objectPositions = new Map(this.devices.filter(item => item.pushable).map(item => [
      item.id, snapshot.objects?.[item.id] ? { ...snapshot.objects[item.id] } : { x: item.x, y: item.y }
    ]));
    this.phaseTimes = new Map((this.config.phases ?? []).map(phase => [phase.id, snapshot.phases?.[phase.id] ?? phase.offsetMs ?? 0]));
    this.plateHoldTimes = new Map(this.devices.filter(item => item.type === 'plate').map(plate => [plate.id, snapshot.plateHoldTimes?.[plate.id] ?? 0]));
    for (const companion of this.companions) {
      const saved = snapshot.companions?.[companion.id];
      companion.x = saved?.x ?? companion.x; companion.y = saved?.y ?? companion.y;
      companion.mode = saved?.mode ?? 'follow'; companion.taskIndex = saved?.taskIndex ?? 0; companion.ownerIndex = saved?.ownerIndex ?? 0;
      if (!saved) { companion.x = companion.recovery.x; companion.y = companion.recovery.y; companion.taskIndex = 0; companion.ownerIndex = 0; }
      companion.waitX = saved?.waitX ?? companion.x; companion.waitY = saved?.waitY ?? companion.y;
    }
    this.sequenceProgress = snapshot.sequenceProgress;
    this.completed = snapshot.completed;
    return true;
  }

  render(ctx) {
    if (!this.config) return;
    for (const beam of this.config.beams ?? []) {
      const aligned = this.states.get(beam.deviceId) === beam.target;
      ctx.save(); ctx.globalAlpha = aligned ? 0.95 : 0.22;
      ctx.strokeStyle = aligned ? '#fff4a8' : '#9db7c7'; ctx.lineWidth = aligned ? 5 : 3;
      ctx.shadowColor = '#fff4a8'; ctx.shadowBlur = aligned ? 14 : 0;
      ctx.beginPath(); ctx.moveTo(beam.from.x, beam.from.y); ctx.lineTo(beam.to.x, beam.to.y); ctx.stroke(); ctx.restore();
    }
    for (const current of this.config.currents ?? []) {
      const active = this.#conditionMet(current.when);
      ctx.save(); ctx.globalAlpha = active ? 0.45 : 0.12; ctx.strokeStyle = '#9cecff'; ctx.lineWidth = 3;
      const speed = Math.hypot(current.vx ?? 0, current.vy ?? 0) || 1;
      const ux = (current.vx ?? 0) / speed, uy = (current.vy ?? 0) / speed;
      const tipOffset = 28, headLength = 12, headWidth = 6;
      for (let x = current.x + 38; x < current.x + current.w - 20; x += 95) {
        const y = current.y + current.h / 2;
        const tipX = x + ux * tipOffset, tipY = y + uy * tipOffset;
        const baseX = tipX - ux * headLength, baseY = tipY - uy * headLength;
        const perpX = -uy * headWidth, perpY = ux * headWidth;
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(tipX, tipY); ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(tipX, tipY);
        ctx.lineTo(baseX + perpX, baseY + perpY);
        ctx.moveTo(tipX, tipY);
        ctx.lineTo(baseX - perpX, baseY - perpY);
        ctx.stroke();
      }
      ctx.restore();
    }
    for (const field of this.magneticFields ?? []) {
      const polarity = this.states.get(field.controllerDeviceId) ?? 0;
      const conditionActive = this.#conditionMet(field.when);
      const active = conditionActive && (polarity === 1 || polarity === 2);
      const color = polarity === 1 ? '#77dfff' : polarity === 2 ? '#ffb36b' : '#9aafbd';
      ctx.save();
      ctx.globalAlpha = active ? 0.24 : 0.08;
      ctx.strokeStyle = color;
      ctx.lineWidth = active ? 3 : 2;
      ctx.setLineDash([12, 9]);
      ctx.beginPath();
      ctx.arc(field.x, field.y, field.radius, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);
      if (active) {
        for (let index = 0; index < 8; index += 1) {
          const angle = index * Math.PI / 4;
          const inward = polarity === 1;
          const startRadius = field.radius * (inward ? 0.9 : 0.68);
          const endRadius = field.radius * (inward ? 0.68 : 0.9);
          const startX = field.x + Math.cos(angle) * startRadius;
          const startY = field.y + Math.sin(angle) * startRadius;
          const endX = field.x + Math.cos(angle) * endRadius;
          const endY = field.y + Math.sin(angle) * endRadius;
          ctx.beginPath();
          ctx.moveTo(startX, startY);
          ctx.lineTo(endX, endY);
          ctx.stroke();
        }
      }
      ctx.globalAlpha = active ? 0.88 : 0.42;
      ctx.fillStyle = color;
      ctx.font = 'bold 11px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(
        !conditionActive || polarity === 0 ? 'MAGNETIC FIELD OFF' : polarity === 1 ? 'ATTRACT' : 'REPEL',
        field.x, field.y - field.radius - 12
      );
      ctx.restore();
    }
    for (const phase of this.config.phases ?? []) {
      const active = this.#phaseActive(phase.id);
      const x = phase.x ?? 0, y = phase.y ?? 0;
      ctx.save(); ctx.globalAlpha = 0.92; ctx.fillStyle = active ? '#ffd78a' : '#9bb8c8';
      ctx.font = 'bold 12px system-ui, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(`${phase.label ?? phase.id}: ${active ? (phase.activeLabel ?? 'SURGE') : (phase.restLabel ?? 'LULL')}`, x, y);
      ctx.globalAlpha = 0.28; ctx.fillRect(x - 54, y + 7, 108, 4);
      ctx.globalAlpha = 0.9; ctx.fillRect(x - 54, y + 7, 108 * ((this.phaseTimes.get(phase.id) ?? 0) / phase.periodMs), 4);
      ctx.restore();
    }
    for (const companion of this.companions) {
      ctx.save(); ctx.translate(companion.x, companion.y); ctx.fillStyle = '#b7ffd7'; ctx.strokeStyle = '#e6fff2'; ctx.lineWidth = 2; ctx.shadowColor = '#78f0bd'; ctx.shadowBlur = 14;
      ctx.beginPath(); ctx.ellipse(0, 0, 18, 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-14, 0); ctx.lineTo(-25, -8); ctx.lineTo(-25, 8); ctx.closePath(); ctx.fill();
      ctx.fillStyle = '#163d38'; ctx.beginPath(); ctx.arc(8, -3, 2, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    }
    for (const school of this.schools) {
      ctx.save(); ctx.translate(school.x, school.y); ctx.fillStyle = '#baf7ff'; ctx.shadowColor = '#71eaff'; ctx.shadowBlur = 12;
      for (let i = 0; i < 5; i++) {
        const offset = (i - 2) * 15;
        ctx.beginPath(); ctx.ellipse(offset, Math.sin((school.x + i * 19) * 0.015) * 5, 7, 4, 0, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.moveTo(offset - 5, 0); ctx.lineTo(offset - 11, -4); ctx.lineTo(offset - 11, 4); ctx.closePath(); ctx.fill();
      }
      ctx.restore();
    }
    const livingReef = this.config.id === 'living-reef';
    if (livingReef) {
      const blooms = this.devices.filter(item => (this.config.required ?? []).some(required => required.deviceId === item.id));
      const points = [...blooms.map(item => this.#position(item)), ...(this.config.gateTarget ? [this.config.gateTarget] : [])];
      ctx.save();
      for (let index = 0; index < points.length - 1; index += 1) {
        const from = points[index], to = points[index + 1];
        const lit = index < blooms.length && this.states.get(blooms[index].id) === true;
        const dx = to.x - from.x;
        const control1 = { x: from.x + dx * 0.34, y: from.y - 62 };
        const control2 = { x: from.x + dx * 0.68, y: to.y - 62 };
        ctx.globalAlpha = lit ? 0.78 : 0.13;
        ctx.strokeStyle = lit ? '#8df4d5' : '#9bc9c1';
        ctx.lineWidth = lit ? 5 : 2;
        ctx.shadowColor = '#8df4d5';
        ctx.shadowBlur = lit ? 15 : 0;
        ctx.beginPath();
        ctx.moveTo(from.x, from.y);
        ctx.bezierCurveTo(control1.x, control1.y, control2.x, control2.y, to.x, to.y);
        ctx.stroke();
        if (lit) {
          const progress = (this.elapsedMs % 1500) / 1500;
          for (let dot = 0; dot < 3; dot += 1) {
            const t = (progress + dot / 3) % 1;
            const inverse = 1 - t;
            const x = inverse ** 3 * from.x + 3 * inverse ** 2 * t * control1.x +
              3 * inverse * t ** 2 * control2.x + t ** 3 * to.x;
            const y = inverse ** 3 * from.y + 3 * inverse ** 2 * t * control1.y +
              3 * inverse * t ** 2 * control2.y + t ** 3 * to.y;
            ctx.globalAlpha = 0.95;
            ctx.fillStyle = '#d8fff1';
            ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill();
          }
        }
      }
      ctx.restore();
    }

    for (const item of this.devices) {
      if (!this.#visible(item)) continue;
      const state = this.states.get(item.id), position = this.#position(item);
      const active = state === true || (item.type === 'polarity' ? state !== 0 : (typeof state === 'number' && state === (item.target ?? 1)));
      const sequenceIndex = this.config.sequence?.indexOf(item.id) ?? -1;
      const waitingForSequence = sequenceIndex >= 0 && sequenceIndex === this.sequenceProgress && !active;
      const color = active ? '#8df4c7' : '#f5c879';
      const pulse = Math.min(1, (item.pulseMs ?? 0) / 1250);
      ctx.save(); ctx.translate(position.x, position.y);
      ctx.globalAlpha = item.hidden ? Math.min(1, item.revealMs / 700) : 1;
      if (waitingForSequence) {
        ctx.save();
        ctx.globalAlpha = 0.72;
        ctx.strokeStyle = '#fff4a8';
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.arc(0, 0, 29 + Math.sin(this.elapsedMs / 180) * 3, 0, Math.PI * 2); ctx.stroke();
        ctx.restore();
      }
      if (item.type === 'polarity') {
        drawMagneticCoil(ctx, state, this.elapsedMs);
      } else if (item.magnetic && item.type === 'move') {
        drawMagneticRelic(ctx, active, this.elapsedMs);
      } else if (item.resonant && item.type === 'move') {
        drawResonantCrystal(ctx, active, this.elapsedMs);
      } else if (livingReef && item.id === 'bubble-vent') {
        drawBubbleGeyser(ctx, active, this.elapsedMs);
      } else if (livingReef) {
        drawCoralBloom(ctx, item, active, this.elapsedMs);
      } else if (this.config.id === 'anemone-gardens' && item.id === 'garden-shell-weight') {
        drawPearlShell(ctx, active, this.elapsedMs);
      } else if (this.config.id === 'anemone-gardens' && item.id === 'shell-plate') {
        drawPressureCradle(ctx, active);
      } else if (this.config.id === 'anemone-gardens' && item.id === 'garden-lantern') {
        drawGardenLantern(ctx, active, this.elapsedMs);
      } else if (this.config.id === 'anemone-gardens') {
        drawAnemone(ctx, item, active, this.elapsedMs);
      } else if (this.config.id === 'heart-of-the-reef') {
        drawReefHeart(ctx, item, active, this.elapsedMs);
      } else if (['forgotten-entrance', 'colossus-sanctuary'].includes(this.config.id) && item.type === 'rotate') {
        drawTempleMirror(ctx, state, active, this.elapsedMs);
      } else if (['forgotten-entrance', 'colossus-sanctuary'].includes(this.config.id) && item.type === 'receiver') {
        drawRuinPrism(ctx, active, this.elapsedMs);
      } else if (this.config.id === 'flooded-archives' && item.type === 'toggle') {
        drawSluiceGate(ctx, active, this.elapsedMs);
      } else if (this.config.id === 'flooded-archives' && (item.type === 'move' || item.type === 'plate')) {
        if (item.type === 'move') drawStoneWeight(ctx, active);
        else drawPressureCradle(ctx, active);
      } else if (this.config.id === 'colossus-sanctuary' && item.type === 'toggle') {
        drawPressureValve(ctx, active, this.elapsedMs);
      } else if (this.config.id === 'colossus-sanctuary' && (item.type === 'move' || item.type === 'plate')) {
        if (item.type === 'move') drawStoneWeight(ctx, active);
        else drawPressureCradle(ctx, active);
      } else {
        ctx.shadowColor = color; ctx.shadowBlur = active ? 16 : 7;
        ctx.fillStyle = active ? 'rgba(75,220,165,.28)' : 'rgba(245,200,121,.2)';
        ctx.strokeStyle = color; ctx.lineWidth = 3; ctx.beginPath();
        if (item.type === 'rotate') ctx.rect(-17, -17, 34, 34);
        else if (item.type === 'move') ctx.rect(-19, -13, 38, 26);
        else if (item.type === 'plate') ctx.rect(-(item.w ?? 84) / 2, -(item.h ?? 28) / 2, item.w ?? 84, item.h ?? 28);
        else ctx.arc(0, 0, 19, 0, Math.PI * 2);
        ctx.fill(); ctx.stroke();
      }
      if (pulse > 0) {
        ctx.save();
        ctx.globalAlpha = pulse * 0.9;
        ctx.strokeStyle = livingReef ? '#e5fff4' : color;
        ctx.lineWidth = 4;
        ctx.shadowColor = livingReef ? '#a4ffdf' : color;
        ctx.shadowBlur = 18;
        ctx.beginPath(); ctx.arc(0, 0, 23 + (1 - pulse) * 54, 0, Math.PI * 2); ctx.stroke();
        ctx.restore();
      }
      ctx.shadowBlur = 0;
      ctx.fillStyle = color; ctx.font = 'bold 12px system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      const occupancy = this.plateOccupancy.get(item.id);
      const glyph = item.type === 'plate' && occupancy ? `${Math.min(occupancy.count, 9)}/${occupancy.required}` :
        sequenceIndex >= 0 ? (active ? '✓' : String(sequenceIndex + 1)) :
        item.type === 'polarity' ? (state === 1 ? '+' : state === 2 ? '−' : '○') :
        item.type === 'rotate' || item.type === 'move' ? String(state + 1) : active ? '✓' : '○';
      if (!livingReef && this.config.id !== 'heart-of-the-reef') ctx.fillText(glyph, 0, 1);
      ctx.fillStyle = '#f2fbff'; ctx.font = '11px system-ui, sans-serif';
      const hasCustomIcon = ['living-reef', 'anemone-gardens', 'heart-of-the-reef'].includes(this.config.id);
      ctx.fillText(item.label, 0, hasCustomIcon ? -48 : -31);
      ctx.restore();
    }
    for (const trace of this.echoTraces) {
      const alpha = Math.min(1, trace.remainingMs / 700);
      const color = trace.signature === 'ring' ? '#c7a9ff' :
        trace.signature === 'damped' ? '#91a2b1' :
        trace.signature === 'relay' ? '#8df4d5' : '#a9efff';
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineWidth = trace.signature === 'relay' ? 4 : 2;
      ctx.setLineDash(trace.signature === 'ring' ? [4, 6] : trace.signature === 'damped' ? [2, 7] : []);
      ctx.beginPath();
      ctx.moveTo(trace.x1, trace.y1);
      ctx.lineTo(trace.x2, trace.y2);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(trace.x2, trace.y2, trace.signature === 'ring' ? 13 : 5, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
    if (this.nearbyCompanion) {
      const labels = { follow: 'WAIT', wait: 'ASSIST', assist: 'FOLLOW' };
      ctx.save(); ctx.fillStyle = '#e8fff3'; ctx.font = 'bold 12px system-ui, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(`E  COMMAND: ${labels[this.nearbyCompanion.mode] ?? 'FOLLOW'}`, this.nearbyCompanion.x, this.nearbyCompanion.y - 34); ctx.restore();
    }
    if (!this.completed && this.nearby && this.#visible(this.nearby)) {
      const position = this.#position(this.nearby);
      ctx.save(); ctx.fillStyle = '#f5fbff'; ctx.font = 'bold 13px system-ui, sans-serif'; ctx.textAlign = 'center';
      const prompt = this.nearby.pushable ? 'SWIM TO PUSH' :
        this.nearby.type === 'polarity' ? 'E  CHANGE POLARITY' : 'E  INTERACT';
      ctx.fillText(prompt, position.x, position.y - 52); ctx.restore();
    }
  }
}
