// "From one machine to a resilient pool": one board, one camera, one story.
// frame(P, t, scenario) is pure. P is scroll position in beats (0 to 6), t is
// seconds of ambient motion, and scenario is 'everyday' (default) or 'coding'.
// The page patches nodes by id; storySvg() renders any frame to a string for
// the server-rendered first frame and for scripts/render-story.mjs.
import { BANDWIDTH, MODELS, TIERS, place } from './placement.mjs';

export const VIEW = { w: 640, h: 400 };
/** Resting frame for each of the 6 beats, used when reduced motion is on. */
export const POSTERS = [0.58, 1.72, 2.66, 3.71, 4.73, 5.97];
/** The camera pans between beats over the last stretch of each one. */
const PAN = [0.76, 1];

export const SCENARIOS = {
  everyday: {
    label: 'Everyday',
    app: 'Your app',
    prompt: 'Check this lease',
    tag: 'contracts',
    specialist: 'Contract helper',
    others: ['Style editor', 'Translator'],
    drafts: ['Your', 'deposit', 'is', 'due'],
    corrected: 'capped',
    opening: 'Your deposit is capped',
    reply: "Your deposit is capped at two months' rent.",
  },
  coding: {
    label: 'Coding',
    app: 'Your editor',
    prompt: 'fix parse_header',
    tag: 'code review',
    specialist: 'Rust reviewer',
    others: ['Test writer', 'Docs writer'],
    drafts: ['fn', 'parse_', 'header', '(s:'],
    corrected: '(buf:',
    opening: 'fn parse_header(buf:',
    reply: 'fn parse_header(buf: &[u8]) -> Result<Header>',
  },
};

const SOLO_MACHINES = [{ tier: 'unified', capacityGB: 16 }];
export const SOLO = place(MODELS['70b'], SOLO_MACHINES);

const POOL_MACHINES = [
  { tier: 'vram', capacityGB: 16 },
  { tier: 'unified', capacityGB: 16 },
  { tier: 'ram', capacityGB: 8 },
];
export const POOL = place(MODELS['70b'], POOL_MACHINES);
const LAYERS = MODELS['70b'].layers;
const POOL_GB = POOL_MACHINES.reduce((sum, { capacityGB }) => sum + capacityGB, 0);
const SOLO_WAIT = Math.floor((SOLO.counts.ssd * SOLO.layerGB) / BANDWIDTH.ssd);

const INK = 'var(--fdc-ink)';
const MUTED = 'var(--fdc-muted)';
const RAISED = 'var(--fdc-raised)';
const EDGE = 'var(--fdc-edge)';
const INV = 'var(--fdc-ink-inv)';
const FAULT = 'var(--fdc-fault)';
const TIER = { vram: 'var(--fdc-vram)', unified: 'var(--fdc-unified)', ram: 'var(--fdc-ram)', ssd: 'url(#st-hatch)' };

// --- maths -------------------------------------------------------------------
const clamp = (v) => Math.min(1, Math.max(0, v));
const seg = (v, a, b) => clamp((v - a) / (b - a));
const ease = (v) => v * v * (3 - 2 * v);
const move = (v, a, b) => ease(seg(v, a, b));
const lerp = (a, b, v) => a + (b - a) * v;
const bump = (v, a, b, c) => move(v, a, b) * (1 - move(v, b, c));
const r = (v) => Math.round(v * 100) / 100;
const pickScenario = (name) => SCENARIOS[name] ?? SCENARIOS.everyday;

/** Point at fraction f along a polyline. */
function along(points, f) {
  const lengths = points.slice(1).map(([x, y], i) => Math.hypot(x - points[i][0], y - points[i][1]));
  let d = clamp(f) * lengths.reduce((a, b) => a + b, 0);
  for (let i = 0; i < lengths.length; i++) {
    if (d <= lengths[i] || i === lengths.length - 1) {
      const u = lengths[i] ? d / lengths[i] : 0;
      return [lerp(points[i][0], points[i + 1][0], u), lerp(points[i][1], points[i + 1][1], u)];
    }
    d -= lengths[i];
  }
}

// --- tiny node builder -------------------------------------------------------
const n = (tag, attrs = {}, ...kids) => ({ tag, attrs, kids: kids.flat() });
const g = (attrs, ...kids) => n('g', attrs, ...kids);
const text = (x, y, cls, value, attrs = {}) => n('text', { x, y, class: cls, fill: cls === 'st-s' ? MUTED : INK, ...attrs }, value);
const path = (points) => 'M' + points.map((p) => p.join(' ')).join('L');

function chip(id, x, y, w, h, tier, label, labelId) {
  const stroke = tier ? TIER[tier] : 'var(--fdc-edge-strong)';
  let pins = '';
  for (let px = x + 14; px <= x + w - 14; px += 14) pins += `M${px} ${y - 6}v6M${px} ${y + h}v6`;
  const titleAttrs = labelId ? { id: labelId } : {};
  return g({ id },
    n('path', { d: pins, stroke: 'var(--fdc-edge-strong)', 'stroke-width': 4 }),
    n('rect', { id: `${id}-glow`, x, y, width: w, height: h, rx: 3, fill: 'none', stroke, 'stroke-width': 12, opacity: 0 }),
    n('rect', { id: `${id}-body`, x, y, width: w, height: h, rx: 3, fill: RAISED, stroke, 'stroke-width': 1.75 }),
    text(x + 14, y + 26, 'st-l', label, titleAttrs));
}

// --- world (6 stations) ------------------------------------------------------
const ORIGIN = [[0, 0], [760, 40], [1520, 0], [2280, 40], [3040, 0], [3800, 40]];
// Vertical centre of each station's artwork.
const FOCUS = [188, 188, 152, 190, 190, 194];
const at = (beat, ...points) => points.map(([x, y]) => [x + ORIGIN[beat][0], y + ORIGIN[beat][1]]);

const TRACES = [
  [...at(0, [580, 192], [680, 192]), ...at(1, [-50, 98], [20, 98])],
  at(1, [20, 98], [610, 98]),
  [...at(2, [325, 200], [650, 200]), ...at(3, [-53, 175], [30, 175])],
  [...at(3, [610, 175], [710, 175]), ...at(4, [-20, 105], [30, 105])],
  [...at(4, [610, 115], [700, 115]), ...at(5, [-20, 115], [30, 115])],
];
const ENTRY = at(2, [196, 200], [325, 200]);

// Each entry: [startP, endP, polyline]. Between entries the packet fades to 0
// before jumping to the next segment's origin, so visible motion never jumps.
const MOVES = [
  [0.72, 1.02, TRACES[0]],
  [1.46, 1.74, TRACES[1]],
  [2.16, 2.30, ENTRY],
  [2.60, 3.02, TRACES[2]],
  [3.74, 4.03, TRACES[3]],
  [4.75, 5.03, TRACES[4]],
];

function packet(P) {
  let pos = MOVES[0][2][0];
  MOVES.forEach(([a, b, points], i) => {
    if (P >= a) pos = along(points, move(P, a, b));
    if (P > b + 0.04 && MOVES[i + 1]) pos = MOVES[i + 1][2][0];
  });
  return pos;
}

// Beat 0 (Solo): one laptop running 70B alone (26 unified + 54 NVMe).
const SOLO_STRIP = { x: 40, y: 34, pitch: 7, w: 5.4, h: 28 };
const SOLO_MEM = { x: 56, y: 178, pitch: 15.2, w: 10, h: 36, perRow: 13, rowGap: 44 };
const SOLO_SSD = { x: 346, y: 178, pitch: 11.8, w: 7.5, h: 24, perRow: 18, rowGap: 32 };
const soloMemSlot = (i) => ({
  x: SOLO_MEM.x + (i % SOLO_MEM.perRow) * SOLO_MEM.pitch,
  y: SOLO_MEM.y + Math.floor(i / SOLO_MEM.perRow) * SOLO_MEM.rowGap,
  w: SOLO_MEM.w,
  h: SOLO_MEM.h,
});
const soloSsdSlot = (i) => ({
  x: SOLO_SSD.x + (i % SOLO_SSD.perRow) * SOLO_SSD.pitch,
  y: SOLO_SSD.y + Math.floor(i / SOLO_SSD.perRow) * SOLO_SSD.rowGap,
  w: SOLO_SSD.w,
  h: SOLO_SSD.h,
});
const SOLO_WINDOW = { x: 256, y: 178, w: 10, h: 36 };
const soloTicks = Array.from({ length: LAYERS }, (_, i) => {
  const inMem = i < SOLO.counts.unified;
  return {
    tier: inMem ? 'unified' : 'ssd',
    to: inMem ? soloMemSlot(i) : soloSsdSlot(i - SOLO.counts.unified),
  };
});

// Beat 1 (Pool): every layer has a place in the strip and a slot in a machine.
const STRIP = { x: 40, y: 34, pitch: 7, w: 5.4, h: 30 };
const SOCKET = {
  vram: { x: 54, y: 178, pitch: 13.6, w: 9, h: 38, perRow: 13, rowGap: 46 },
  unified: { x: 284, y: 178, pitch: 13.6, w: 9, h: 38, perRow: 13, rowGap: 46 },
  ram: { x: 512, y: 178, pitch: 13.2, w: 9, h: 38, perRow: 6, rowGap: 46 },
  ssd: { x: 412, y: 328, pitch: 10.9, w: 7.5, h: 28, perRow: 17, rowGap: 0 },
};
const slot = (tier, i) => {
  const s = SOCKET[tier];
  return { x: s.x + (i % s.perRow) * s.pitch, y: s.y + Math.floor(i / s.perRow) * s.rowGap, w: s.w, h: s.h };
};
const SWEEP = { vram: [1.49, 1.57], unified: [1.585, 1.65], ram: [1.66, 1.7], ssd: [1.7, 1.725] };
const ticks = TIERS.flatMap((tier) => Array.from({ length: POOL.counts[tier] }, (_, i) => ({
  tier,
  to: slot(tier, i),
  lit: lerp(...SWEEP[tier], i / POOL.counts[tier]),
})));
const WINDOW = slot('ram', POOL.counts.ram);

// Beat 2 (Route): three specialists on one base model. The middle one is picked,
// so its row sits on the packet's path, and the last is still loading.
const SPECIALIST_ROWS = [138, 182, 226];
const PICKED = 1;
const specialists = ({ specialist, others }) => [others[0], specialist, others[1]];

// Beat 3 (Split): sixteen KV blocks, twelve already cached.
const CACHED = 12;
const blocks = Array.from({ length: 16 }, (_, i) => ({
  from: { x: 48 + (i % 8) * 26, y: 118 + Math.floor(i / 8) * 42, w: 20, h: 32 },
  to: { x: 406 + i * 11.8, y: 238, w: 9, h: 24 },
}));
const LANES = [128, 152, 176, 204];

// Beat 4 (Draft): three drafts hold, the fourth is replaced by the target's own token.
const DRAFT_W = 76;
const draftSlot = (i) => [268 + i * 82, 104];
const replySlot = (i) => [50 + i * 82, 256];

// Beat 5 (Survive): encrypted progress saved while the spot node is healthy.
const SAVED = 6;
const TO_VAULT = [[120, 180], [120, 312], [220, 312]];
const FROM_VAULT = [[420, 312], [520, 312], [520, 180]];

function world(scenarioName = 'everyday') {
  const sc = pickScenario(scenarioName);
  const line = (points, attrs) => n('path', { d: path(points), fill: 'none', 'stroke-width': 3, 'stroke-linejoin': 'round', ...attrs });
  const trace = (points, id) => [
    line(points, { stroke: EDGE }),
    line(points, { id, stroke: INK, pathLength: 1, 'stroke-dasharray': '1 1' }),
  ];
  const flow = (id, points, stroke) => [
    line(points, { stroke: EDGE }),
    line(points, { id, stroke, 'stroke-dasharray': '10 8' }),
  ];
  const region = (i, ...kids) => g({ id: `st-r${i}`, transform: `translate(${ORIGIN[i].join(' ')})` }, ...kids);
  const end = { 'text-anchor': 'end' };
  const middle = { 'text-anchor': 'middle' };
  const live = (id, x, y, cls, value, attrs) => text(x, y, cls, value, { id, ...attrs });
  const { counts } = POOL;

  return g({ id: 'st-world' },
    n('rect', { x: -400, y: -300, width: 5300, height: 1100, fill: 'url(#st-dots)' }),
    trace(ENTRY, 'st-t-in'),
    TRACES.flatMap((points, i) => trace(points, `st-t${i}`)),

    // Beat 0, Solo: one laptop, with the rest of the model on its SSD
    region(0,
      text(40, 20, 'st-s', `A 70B model, ${LAYERS} layers, one machine`),
      chip('st-solo-mac', 40, 118, 244, 162, 'unified', 'Your laptop, 16 GB'),
      text(54, 165, 'st-s', `${SOLO.counts.unified} layers in memory`),
      n('rect', { x: SOLO_WINDOW.x, y: SOLO_WINDOW.y, width: SOLO_WINDOW.w, height: SOLO_WINDOW.h, fill: 'none', stroke: 'var(--fdc-ssd)', 'stroke-dasharray': '3 2' }),
      n('rect', { x: 326, y: 118, width: 254, height: 162, rx: 3, fill: RAISED, stroke: 'var(--fdc-ssd)', 'stroke-width': 1.75, 'stroke-dasharray': '5 3' }),
      text(342, 144, 'st-l', 'Its SSD'),
      text(342, 165, 'st-s', `${SOLO.counts.ssd} layers read as needed`),
      text(40, 318, 'st-s', `Each word waits at least ${SOLO_WAIT} s for the SSD`),
      soloTicks.map((_, i) => n('rect', { id: `st-sk${i}`, rx: 1 })),
      n('rect', { id: 'st-solo-page', rx: 1, fill: TIER.ssd, stroke: 'var(--fdc-ssd)' })),

    // Beat 1, Pool: the same laptop, joined by two more machines
    region(1,
      text(40, 20, 'st-s', `Same model, ${POOL_MACHINES.length} machines, ${POOL_GB} GB between them`),
      chip('st-gpu', 40, 120, 200, 156, 'vram', 'Gaming PC'),
      text(54, 165, 'st-s', `${counts.vram} layers`),
      chip('st-mac', 270, 120, 200, 156, 'unified', 'Your laptop'),
      text(284, 165, 'st-s', `${counts.unified} layers`),
      chip('st-ram', 500, 120, 100, 156, 'ram', 'Server'),
      text(514, 165, 'st-s', `${counts.ram} layers`),
      n('rect', { x: 400, y: 318, width: 200, height: 48, rx: 3, fill: RAISED, stroke: 'var(--fdc-ssd)', 'stroke-width': 1.75, 'stroke-dasharray': '5 3' }),
      text(386, 348, 'st-s', `${counts.ssd} left on SSD: ${Math.round(SOLO.counts.ssd / counts.ssd)}× less waiting`, end),
      n('rect', { x: WINDOW.x, y: WINDOW.y, width: WINDOW.w, height: WINDOW.h, fill: 'none', stroke: 'var(--fdc-ssd)', 'stroke-dasharray': '3 2' }),
      ticks.map((_, i) => n('rect', { id: `st-k${i}`, rx: 1 })),
      n('rect', { id: 'st-page', rx: 1, fill: TIER.ssd, stroke: 'var(--fdc-ssd)' })),

    // Beat 2, Route: the app tags a request, the router picks a specialist
    region(2,
      flow('st-ask', [[325, 158], [325, 100]], INK),
      chip('st-client', 20, 146, 176, 108, null, sc.app, 'st-app-label'),
      live('st-prompt', 34, 204, 'st-c', ''),
      live('st-tag', 34, 234, 'st-s', `tag: ${sc.tag}`),
      chip('st-gateway', 258, 158, 134, 84, null, 'Router'),
      text(272, 228, 'st-s', 'reads the tag'),
      n('circle', { id: 'st-stamp', cx: 325, cy: 65, r: 10, fill: 'none', stroke: INK, 'stroke-width': 2, opacity: 0 }),
      chip('st-control', 235, 30, 180, 70, null, 'Access check'),
      text(249, 82, 'st-s', 'once, up front'),
      chip('st-base', 440, 92, 180, 184, 'vram', 'Your 70B model'),
      SPECIALIST_ROWS.map((y, i) => n('rect', {
        id: `st-row${i}`, x: 452, y, width: 156, height: 36, rx: 3, fill: RAISED,
        stroke: i === 2 ? 'var(--fdc-edge-strong)' : TIER.vram, 'stroke-width': 1.75, 'stroke-dasharray': i === 2 ? '5 4' : 'none',
      })),
      SPECIALIST_ROWS.map((y, i) => live(`st-row${i}t`, 464, y + 23, 'st-s', specialists(sc)[i])),
      text(440, 306, 'st-s', 'Dashed: still loading'),
      n('circle', { id: 'st-probe', r: 5, fill: INK, opacity: 0 })),

    // Beat 3, Split: cached blocks stay put, new ones are read and handed over
    region(3,
      flow('st-kvlink', [[270, 175], [390, 175]], INK),
      text(330, 148, 'st-s', 'Hand over', middle),
      chip('st-prefill', 30, 70, 240, 210, 'unified', 'Prompt reader'),
      text(44, 264, 'st-s', `Reads only the ${blocks.length - CACHED} new parts`),
      text(30, 314, 'st-s', `${CACHED} of ${blocks.length} parts already read`),
      blocks.map(({ from }) => n('rect', { x: from.x, y: from.y, width: from.w, height: from.h, rx: 1, fill: 'none', stroke: EDGE })),
      blocks.map(({ from }, i) => n('rect', { id: `st-b${i}`, x: from.x, width: from.w, rx: 1, fill: TIER.unified })),
      chip('st-decode', 390, 70, 220, 210, 'vram', 'Reply writer'),
      text(390, 314, 'st-s', 'Other replies keep moving'),
      LANES.map((y, i) => n('line', { id: `st-l${i}`, x1: 406, x2: 594, y1: y, y2: y, stroke: i === 3 ? INK : TIER.vram, 'stroke-width': i === 3 ? 10 : 7, 'stroke-dasharray': '16 9' })),
      blocks.map((_, i) => n('rect', { id: `st-h${i}`, rx: 1 }))),

    // Beat 4, Draft: a small helper guesses, the main model checks
    region(4,
      flow('st-draftlink', [[180, 105], [250, 105]], INK),
      chip('st-drafter', 30, 60, 150, 90, 'ram', 'Fast helper'),
      text(44, 112, 'st-s', 'guesses 4'),
      text(44, 134, 'st-s', 'pieces ahead'),
      chip('st-target', 250, 40, 360, 150, 'vram', 'Your 70B model'),
      text(264, 90, 'st-s', 'checks all four in one pass'),
      n('rect', { x: 30, y: 240, width: 580, height: 68, rx: 3, fill: 'none', stroke: EDGE, 'stroke-dasharray': '5 4' }),
      text(30, 228, 'st-s', 'Reply'),
      [...sc.drafts, sc.corrected].map((word, i) => g({ id: `st-d${i}` },
        n('rect', { id: `st-d${i}r`, width: DRAFT_W, height: 36, rx: 3, 'stroke-width': 1.75 }),
        live(`st-d${i}t`, DRAFT_W / 2, 23, 'st-c', word, middle))),
      n('rect', { id: 'st-scan', x: 258, width: 344, height: 3, fill: INK }),
      live('st-sum', 30, 344, 'st-s', '3 kept and 1 fixed in a single pass')),

    // Beat 5, Survive: progress is saved, another machine finishes, late work is refused
    region(5,
      flow('st-save', TO_VAULT, TIER.vram),
      flow('st-restore', FROM_VAULT, TIER.ram),
      flow('st-out', [[610, 115], [700, 115]], INK),
      chip('st-spot', 30, 50, 180, 130, 'vram', 'Rented GPU'),
      live('st-spot-s', 44, 98, 'st-s', 'writing'),
      chip('st-heir', 430, 50, 180, 130, 'ram', 'Your server'),
      live('st-heir-s', 444, 98, 'st-s', 'standing by'),
      chip('st-vault', 220, 272, 200, 84, null, 'Saved progress'),
      text(234, 318, 'st-s', 'encrypted'),
      Array.from({ length: SAVED }, (_, i) => n('rect', { id: `st-s${i}`, width: 16, height: 26, rx: 1 })),
      Array.from({ length: SAVED }, (_, i) => n('rect', { id: `st-c${i}`, width: 16, height: 16, rx: 1 })),
      n('line', { id: 'st-fence', x1: 320, x2: 320, y2: 206, stroke: FAULT, 'stroke-width': 4 }),
      n('circle', { id: 'st-hit', cx: 318, cy: 115, fill: 'none', stroke: FAULT, 'stroke-width': 2 }),
      live('st-fence-l', 320, 232, 'st-s', 'Late work is refused', middle),
      g({ id: 'st-stale' },
        n('rect', { x: -36, y: -13, width: 72, height: 26, rx: 3, fill: FAULT }),
        text(0, 5, 'st-c', 'late', { ...middle, fill: INV }))),

    [4, 3, 2, 1].map((i) => n('circle', { id: `st-trail${i}`, r: 6 - i, fill: INK })),
    g({ id: 'st-packet' },
      n('circle', { r: 26, fill: 'url(#st-halo)' }),
      n('circle', { r: 7, fill: INK }),
      n('circle', { id: 'st-grant', fill: 'none', stroke: INK, 'stroke-width': 2 })));
}

const DEFS = n('defs', {},
  n('pattern', { id: 'st-hatch', width: 5, height: 5, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' },
    n('line', { x1: 0, y1: 0, x2: 0, y2: 5, stroke: 'var(--fdc-ssd)', 'stroke-width': 3 })),
  n('pattern', { id: 'st-dots', width: 20, height: 20, patternUnits: 'userSpaceOnUse' },
    n('circle', { cx: 10, cy: 10, r: 1, fill: EDGE, opacity: 0.55 })),
  n('radialGradient', { id: 'st-halo' },
    n('stop', { offset: 0, 'stop-color': INK, 'stop-opacity': 0.5 }),
    n('stop', { offset: 1, 'stop-color': INK, 'stop-opacity': 0 })));

// --- animation ---------------------------------------------------------------
export function frame(P, t = 0, scenarioName = 'everyday') {
  const sc = pickScenario(scenarioName);
  const out = {};
  const set = (id, attrs) => { out[id] = { ...out[id], ...attrs }; };
  const box = (id, { x, y, w, h }, attrs) => set(id, { x: r(x), y: r(y), width: r(w), height: r(h), ...attrs });
  const between = (a, b, v) => ({ x: lerp(a.x, b.x, v), y: lerp(a.y, b.y, v), w: lerp(a.w, b.w, v), h: lerp(a.h, b.h, v) });
  const glow = (id, v) => set(`${id}-glow`, { opacity: r(v * 0.4) });
  const march = (id, on, speed = 40) => set(id, { opacity: r(on), 'stroke-dashoffset': r(-(t * speed) % 18) });

  // Camera: rest on each station, then pan smoothly to the next.
  const beat = Math.min(5, Math.floor(P));
  const pan = beat < 5 ? move(P - beat, ...PAN) : 0;
  const next = Math.min(5, beat + 1);
  const cx = lerp(ORIGIN[beat][0], ORIGIN[next][0], pan) + VIEW.w / 2;
  const cy = lerp(ORIGIN[beat][1] + FOCUS[beat], ORIGIN[next][1] + FOCUS[next], pan);
  const zoom = 1 - 0.14 * Math.sin(Math.PI * pan);
  set('st-world', { transform: `translate(${r(VIEW.w / 2 - cx * zoom)} ${r(VIEW.h / 2 - cy * zoom)}) scale(${Math.round(zoom * 1e4) / 1e4})` });
  const shown = ORIGIN.map(([x]) => Math.abs(x + VIEW.w / 2 - cx) < 740);
  shown.forEach((on, i) => set(`st-r${i}`, { display: on ? 'inline' : 'none' }));

  // Packet visibility: strictly 0 before each segment-jump (b + 0.04).
  const visible = MOVES.reduce((acc, [a, b]) => {
    const segVis = move(P, a - 0.02, a) * (1 - move(P, b, b + 0.02));
    return Math.max(acc, segVis);
  }, 0);
  const [px, py] = packet(P);
  set('st-packet', { transform: `translate(${r(px)} ${r(py)}) scale(${r(visible)})`, opacity: r(visible) });
  set('st-grant', { opacity: r(move(P, 2.55, 2.62)), r: r(lerp(26, 12, move(P, 2.55, 2.62))) });
  for (let i = 1; i <= 4; i++) {
    const [x, y] = packet(P - i * 0.012);
    set(`st-trail${i}`, { cx: r(x), cy: r(y), opacity: r(visible * (0.6 - i * 0.12)) });
  }
  const charge = (id, [a, b]) => {
    const f = move(P, a, b);
    set(id, { 'stroke-dashoffset': Math.round((1 - f) * 1e4) / 1e4, opacity: f > 0 ? 1 : 0 });
  };
  charge('st-t0', MOVES[0]);
  charge('st-t1', MOVES[1]);
  charge('st-t-in', MOVES[2]);
  charge('st-t2', MOVES[3]);
  charge('st-t3', MOVES[4]);
  charge('st-t4', MOVES[5]);

  if (shown[0]) {
    const u = P;
    soloTicks.forEach((tick, i) => {
      const start = 0.02 + 0.30 * (i / soloTicks.length);
      const e = move(u, start, start + 0.16);
      const pos = between({ x: SOLO_STRIP.x + i * SOLO_STRIP.pitch, y: SOLO_STRIP.y, w: SOLO_STRIP.w, h: SOLO_STRIP.h }, tick.to, e);
      pos.y -= Math.sin(Math.PI * e) * 14;
      box(`st-sk${i}`, pos, {
        fill: e > 0.35 ? TIER[tick.tier] : MUTED,
        stroke: tick.tier === 'ssd' && e > 0.35 ? 'var(--fdc-ssd)' : 'none',
        opacity: r(lerp(0.9, 0.92, e)),
      });
    });
    glow('st-solo-mac', bump(u, 0.18, 0.45, 0.85));
    const turn = t * 0.85;
    const phase = turn % 1;
    const ride = ease(clamp(phase / 0.6));
    box('st-solo-page', between(soloSsdSlot(Math.floor(turn) % SOLO.counts.ssd), SOLO_WINDOW, ride), {
      opacity: r(move(u, 0.38, 0.46) * (1 - seg(phase, 0.85, 1))),
    });
  }

  if (shown[1]) {
    const u = P - 1;
    ticks.forEach((tick, i) => {
      const start = 0.02 + 0.26 * (i / ticks.length);
      const e = move(u, start, start + 0.14);
      const pos = between({ x: STRIP.x + i * STRIP.pitch, y: STRIP.y, w: STRIP.w, h: STRIP.h }, tick.to, e);
      pos.y -= Math.sin(Math.PI * e) * 16;
      box(`st-k${i}`, pos, {
        fill: e > 0.35 ? TIER[tick.tier] : MUTED,
        stroke: tick.tier === 'ssd' && e > 0.35 ? 'var(--fdc-ssd)' : 'none',
        opacity: r(lerp(lerp(0.9, 0.5, e), 1, move(P, tick.lit, tick.lit + 0.02))),
      });
    });
    glow('st-gpu', bump(P, 1.47, 1.54, 1.6));
    glow('st-mac', bump(P, 1.57, 1.62, 1.69));
    glow('st-ram', move(P, 1.65, 1.7));
    const turn = t * 0.9;
    const phase = turn % 1;
    const ride = ease(clamp(phase / 0.6));
    box('st-page', between(slot('ssd', Math.floor(turn) % POOL.counts.ssd), WINDOW, ride), {
      opacity: r(move(u, 0.42, 0.48) * (1 - seg(phase, 0.85, 1))),
    });
  }

  if (shown[2]) {
    const u = P - 2;
    set('st-app-label', { text: sc.app });
    set('st-tag', { text: `tag: ${sc.tag}` });
    const picked = u > 0.56;
    specialists(sc).forEach((name, i) => set(`st-row${i}t`, { text: name, fill: picked && i === PICKED ? INV : MUTED }));
    set(`st-row${PICKED}`, { fill: picked ? TIER.vram : RAISED });
    const typed = sc.prompt.slice(0, Math.round(sc.prompt.length * seg(u, 0, 0.13)));
    set('st-prompt', { text: u < 0.16 ? `${typed}▌` : typed });
    const ask = u < 0.46 ? move(u, 0.32, 0.42) : 1 - move(u, 0.5, 0.58);
    set('st-probe', { cx: 325, cy: r(lerp(158, 100, ask)), opacity: u > 0.32 && u < 0.58 ? 1 : 0 });
    march('st-ask', bump(u, 0.3, 0.44, 0.62));
    set('st-stamp', { r: r(lerp(20, 150, move(u, 0.42, 0.58))), opacity: r(bump(u, 0.41, 0.44, 0.58)) });
    glow('st-client', bump(u, 0, 0.12, 0.24));
    glow('st-gateway', bump(u, 0.24, 0.3, 0.62));
    glow('st-control', bump(u, 0.38, 0.44, 0.64));
    glow('st-base', move(u, 0.56, 0.64));
  }

  if (shown[3]) {
    const u = P - 3;
    blocks.forEach(({ from, to }, i) => {
      const fresh = i - CACHED;
      const fill = fresh < 0 ? move(u, 0.05 + i * 0.006, 0.09 + i * 0.006) : seg(u, 0.18 + fresh * 0.05, 0.24 + fresh * 0.05);
      const start = 0.42 + i * 0.009;
      const e = move(u, start, start + 0.12);
      set(`st-b${i}`, { y: r(from.y + from.h * (1 - fill)), height: r(from.h * fill), opacity: r(lerp(1, 0.35, e)) });
      const pos = between(from, to, e);
      pos.y = lerp(pos.y, 167, Math.sin(Math.PI * e) * 0.9);
      box(`st-h${i}`, pos, { fill: e > 0.5 ? TIER.vram : TIER.unified, opacity: e > 0 ? 1 : 0 });
    });
    LANES.forEach((_, i) => set(`st-l${i}`, { 'stroke-dashoffset': r(-(t * (26 + i * 3)) % 25) }));
    set('st-l3', { x2: r(lerp(406, 594, move(u, 0.6, 0.72))), opacity: u > 0.6 ? 1 : 0 });
    march('st-kvlink', bump(u, 0.38, 0.5, 0.74), 90);
    glow('st-prefill', bump(u, 0, 0.3, 0.5));
    glow('st-decode', move(u, 0.52, 0.66));
  }

  if (shown[4]) {
    const u = P - 4;
    const words = [...sc.drafts, sc.corrected];
    for (let i = 0; i < 5; i++) {
      const fixed = i === 4;
      const lane = fixed ? 3 : i;
      const [sx, sy] = draftSlot(lane);
      const [tx, ty] = replySlot(lane);
      const fly = fixed ? 1 : move(u, 0.05 + i * 0.05, 0.17 + i * 0.05);
      const drop = i === 3 ? 0 : move(u, 0.57 + lane * 0.02, 0.67 + lane * 0.02);
      const miss = i === 3 ? move(u, 0.46, 0.58) : 0;
      const opacity = fixed ? move(u, 0.5, 0.56) : seg(fly, 0, 0.15) * (1 - miss);
      const size = fixed ? lerp(0.6, 1, move(u, 0.5, 0.57)) : lerp(0.5, 1, fly);
      const x = lerp(lerp(68, sx, fly), tx, drop) + (DRAFT_W / 2) * (1 - size);
      const y = lerp(lerp(87, sy, fly), ty, drop) + miss * 70 + 18 * (1 - size);
      set(`st-d${i}`, { transform: `translate(${r(x)} ${r(y)}) rotate(${r(miss * 16)} 37 18) scale(${r(size)})`, opacity: r(opacity) });
      const kept = fixed || (i < 3 && u > 0.43);
      set(`st-d${i}r`, { fill: kept ? TIER.vram : RAISED, stroke: kept ? TIER.vram : u > 0.43 ? MUTED : TIER.ram });
      set(`st-d${i}t`, { fill: kept ? INV : INK, text: words[i] });
    }
    const slotY = draftSlot(0)[1];
    set('st-scan', { y: r(lerp(slotY - 10, slotY + 44, move(u, 0.34, 0.45))), opacity: r(bump(u, 0.33, 0.39, 0.47)) });
    set('st-sum', { opacity: r(move(u, 0.64, 0.7)) });
    march('st-draftlink', bump(u, 0, 0.14, 0.36), 90);
    glow('st-drafter', bump(u, 0, 0.12, 0.34));
    glow('st-target', bump(u, 0.32, 0.43, 0.62));
  }

  if (shown[5]) {
    const u = P - 5;
    const gone = move(u, 0.34, 0.42);
    const back = move(u, 0.5, 0.64);
    for (let i = 0; i < SAVED; i++) {
      set(`st-s${i}`, { x: 44 + i * 24, y: 130, fill: gone > 0.5 ? EDGE : TIER.vram, opacity: r(lerp(1, 0.25, gone)) });
      const saved = move(u, 0.05 + i * 0.035, 0.14 + i * 0.035);
      const restored = move(u, 0.44 + i * 0.02, 0.56 + i * 0.02);
      const [x, y] = restored > 0
        ? along([[292 + i * 20, 338], ...FROM_VAULT, [452 + i * 24, 143]], restored)
        : along([[120, 150], ...TO_VAULT, [292 + i * 20, 338]], saved);
      set(`st-c${i}`, {
        x: r(x - 8),
        y: r(y - 8),
        fill: restored > 0.6 ? TIER.ram : restored > 0 || saved >= 1 ? MUTED : TIER.vram,
        opacity: saved > 0 ? 1 : 0,
      });
    }
    set('st-spot-body', { stroke: gone > 0.5 ? FAULT : TIER.vram, 'stroke-dasharray': gone > 0.5 ? '6 5' : 'none' });
    set('st-spot-glow', {
      stroke: gone > 0 ? FAULT : TIER.vram,
      opacity: r(Math.max(0.3 * (1 - gone) * move(u, 0.02, 0.08), 0.55 * bump(u, 0.34, 0.38, 0.5))),
    });
    set('st-spot-s', { text: gone > 0.5 ? 'disconnected' : 'writing', fill: gone > 0.5 ? FAULT : MUTED });
    set('st-heir-s', { text: back > 0.5 ? 'carrying on' : 'standing by' });
    glow('st-heir', back);
    glow('st-vault', bump(u, 0.08, 0.28, 0.6));
    march('st-save', bump(u, 0.03, 0.1, 0.38), 60);
    march('st-restore', bump(u, 0.42, 0.5, 0.74), 90);
    march('st-out', move(u, 0.62, 0.7), 60);
    set('st-fence', { y1: r(lerp(206, 30, move(u, 0.42, 0.52))), opacity: u > 0.42 ? 1 : 0 });
    set('st-fence-l', { opacity: r(move(u, 0.46, 0.54)) });
    const approach = seg(u, 0.66, 0.76);
    const rebound = seg(u, 0.76, 0.94);
    const sx = rebound > 0 ? lerp(284, 228, 1 - (1 - rebound) ** 2) : lerp(210, 284, approach * approach);
    set('st-stale', {
      transform: `translate(${r(sx)} ${r(115 + 56 * rebound * rebound)}) rotate(${r(-38 * rebound)})`,
      opacity: r(seg(u, 0.64, 0.68) * (1 - 0.65 * seg(rebound, 0.5, 1))),
    });
    set('st-hit', { r: r(lerp(6, 54, rebound)), opacity: rebound > 0 ? r(1 - rebound) : 0 });
  }
  return out;
}

/**
 * Which beat's words belong on screen at P, and how far through them we are.
 * Words change halfway through the camera pan, so they arrive with the picture.
 */
export function cue(P) {
  const early = 1 - (PAN[0] + PAN[1]) / 2;
  const beat = Math.min(5, Math.floor(P + early));
  return { beat, progress: seg(P, beat ? beat - early : 0, beat < 5 ? beat + 1 - early : 6) };
}

/** What the client has received at scroll position P. */
export function reply(P, scenarioName = 'everyday') {
  const sc = pickScenario(scenarioName);
  const opening = sc.opening.length;
  const mid = Math.min(sc.reply.length, opening + 8);
  const chars = P < 5 ? opening * move(P, 4.58, 4.72)
    : P < 5.5 ? opening + (mid - opening) * seg(P, 5.04, 5.33)
      : mid + (sc.reply.length - mid) * seg(P, 5.64, 5.92);
  return sc.reply.slice(0, Math.round(chars));
}

// --- string rendering --------------------------------------------------------
const escape = (s) => String(s).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
function serialise({ tag, attrs, kids }, patches) {
  const { text: value, ...patch } = patches[attrs.id] ?? {};
  const pairs = Object.entries({ ...attrs, ...patch }).map(([k, v]) => ` ${k}="${escape(v)}"`).join('');
  const body = value !== undefined ? escape(value) : kids.map((kid) => (kid?.tag ? serialise(kid, patches) : escape(kid))).join('');
  return `<${tag}${pairs}>${body}</${tag}>`;
}
/** Inner SVG markup for one frame. */
export function storySvg(P = 0, t = 0, scenarioName = 'everyday') {
  const patches = frame(P, t, scenarioName);
  return serialise(DEFS, patches) + serialise(world(scenarioName), patches);
}
