#!/usr/bin/env python3
"""
Sorting, out loud - a sorting algorithm visualizer with sound.

Run:   python sorting_visualizer.py
Then:  open http://127.0.0.1:8000  (it opens automatically)

Algorithms: Bubble, Selection, Merge, Quick and Bogo sort.
Every comparison and move plays a note: small values are low pitches,
large values are high pitches.

Needs only the Python standard library (3.7+). The page itself runs in
your browser and uses the Web Audio API for sound.
"""

import argparse
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sorting, out loud</title>
<style>
  :root {
    --paper: #E8EDF2;
    --panel: #F7F9FB;
    --ink: #14213D;
    --muted: #53627C;
    --line: #C5CFDB;
    --bar: #4F6D8F;
    --cmp: #F2A03D;
    --move: #D7263D;
    --pivot: #6B3FC4;
    --done: #1F9D6B;
    --band: rgba(20, 33, 61, 0.08);
    --head: "Futura", "Century Gothic", "Avenir Next", "Trebuchet MS", system-ui, sans-serif;
    --body: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--paper);
    color: var(--ink);
    font-family: var(--body);
    line-height: 1.5;
  }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 32px 20px 56px; }
  h1 {
    font-family: var(--head);
    font-size: clamp(2.1rem, 5.5vw, 3.4rem);
    letter-spacing: -0.02em;
    line-height: 1.05;
    margin: 0 0 10px;
  }
  .lede { margin: 0 0 28px; max-width: 62ch; color: var(--muted); font-size: 1.05rem; }

  button, select, input { font: inherit; color: inherit; }
  button:focus-visible, select:focus-visible, input:focus-visible {
    outline: 3px solid var(--pivot);
    outline-offset: 2px;
  }

  .algos { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
  .algos button {
    border: 1.5px solid var(--ink);
    background: transparent;
    padding: 9px 16px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: 600;
  }
  .algos button:hover { background: var(--band); }
  .algos button[aria-pressed="true"] { background: var(--ink); color: var(--paper); }

  .info { display: grid; grid-template-columns: 1fr auto; gap: 8px 32px; align-items: end; margin-bottom: 14px; }
  .info h2 { font-family: var(--head); font-size: 1.5rem; margin: 0; }
  .info p { margin: 2px 0 0; color: var(--muted); max-width: 60ch; }
  .big-o { display: flex; gap: 20px; margin: 0; }
  .big-o div { text-align: left; }
  .big-o dt { font-size: 0.8rem; color: var(--muted); }
  .big-o dd { margin: 0; font-weight: 700; font-variant-numeric: tabular-nums; white-space: nowrap; }
  @media (max-width: 720px) { .info { grid-template-columns: 1fr; } }

  .stage {
    background: var(--panel);
    border: 1.5px solid var(--ink);
    border-radius: 10px;
    height: clamp(280px, 50vh, 480px);
    overflow: hidden;
  }
  canvas { display: block; width: 100%; height: 100%; }

  .readout { display: flex; flex-wrap: wrap; gap: 8px 36px; align-items: baseline; margin: 14px 0 22px; }
  .stat span { display: block; font-size: 0.8rem; color: var(--muted); }
  .stat strong { font-family: var(--head); font-size: 1.6rem; font-variant-numeric: tabular-nums; }
  #status { margin: 0 0 0 auto; color: var(--muted); }
  @media (max-width: 720px) { #status { margin-left: 0; width: 100%; } }

  .legend { display: flex; flex-wrap: wrap; gap: 6px 18px; margin: -8px 0 22px; font-size: 0.85rem; color: var(--muted); }
  .legend i { display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 6px; vertical-align: -1px; }

  .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 18px 28px; align-items: end; }
  .buttons { display: flex; gap: 10px; }
  .buttons button {
    flex: 1;
    padding: 12px 18px;
    border-radius: 6px;
    border: 1.5px solid var(--ink);
    font-weight: 700;
    cursor: pointer;
    background: transparent;
  }
  #go { background: var(--ink); color: var(--paper); }
  #go.stop { background: var(--move); border-color: var(--move); }
  .buttons button:hover { filter: brightness(1.12); }
  label.field { display: block; font-size: 0.9rem; font-weight: 600; }
  label.field output { float: right; font-variant-numeric: tabular-nums; color: var(--muted); font-weight: 500; }
  label.field input[type="range"] { width: 100%; margin: 8px 0 0; accent-color: var(--ink); }
  select { width: 100%; margin-top: 6px; padding: 8px 10px; border: 1.5px solid var(--ink); border-radius: 6px; background: var(--panel); }
  .check { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 0.9rem; }
  .check input { width: 18px; height: 18px; accent-color: var(--ink); }
  .hint { margin-top: 26px; font-size: 0.85rem; color: var(--muted); }
</style>
</head>
<body>
<div class="wrap">
  <h1>Sorting, out loud</h1>
  <p class="lede">Watch five sorting algorithms work, and hear them too. Every comparison and move plays a note: small values sound low, large values sound high.</p>

  <div class="algos" id="algos" role="group" aria-label="Sorting algorithm"></div>

  <div class="info">
    <div>
      <h2 id="info-name"></h2>
      <p id="info-note"></p>
    </div>
    <dl class="big-o">
      <div><dt>Best</dt><dd id="o-best"></dd></div>
      <div><dt>Average</dt><dd id="o-avg"></dd></div>
      <div><dt>Worst</dt><dd id="o-worst"></dd></div>
    </dl>
  </div>

  <div class="stage" id="stage-box"><canvas id="stage" aria-label="Bar chart of the array being sorted"></canvas></div>

  <div class="readout">
    <div class="stat"><span>Comparisons</span><strong id="s-cmp">0</strong></div>
    <div class="stat"><span>Moves</span><strong id="s-mov">0</strong></div>
    <div class="stat" id="shuf-box" hidden><span>Shuffles</span><strong id="s-shuf">0</strong></div>
    <div class="stat"><span>Time</span><strong id="s-time">0.00 s</strong></div>
    <p id="status" role="status">Ready. Press Start.</p>
  </div>

  <div class="legend" aria-hidden="true">
    <span><i style="background:var(--cmp)"></i>Comparing</span>
    <span><i style="background:var(--move)"></i>Moving or writing</span>
    <span><i style="background:var(--pivot)"></i>Pivot or current minimum</span>
    <span><i style="background:var(--done)"></i>In final position</span>
  </div>

  <div class="controls">
    <div class="buttons">
      <button id="go" type="button">Start</button>
      <button id="shuffle" type="button">Shuffle</button>
    </div>
    <label class="field">Bars <output id="o-size"></output>
      <input id="size" type="range" min="8" max="200" value="48">
    </label>
    <label class="field">Speed <output id="o-speed"></output>
      <input id="speed" type="range" min="1" max="100" value="55">
    </label>
    <label class="field">Volume <output id="o-vol"></output>
      <input id="vol" type="range" min="0" max="100" value="60">
    </label>
    <label class="field">Tone
      <select id="wave">
        <option value="sine">Soft (sine)</option>
        <option value="triangle" selected>Warm (triangle)</option>
        <option value="square">Chiptune (square)</option>
        <option value="sawtooth">Buzzy (sawtooth)</option>
      </select>
    </label>
    <label class="check"><input id="sound" type="checkbox" checked> Sound on</label>
  </div>

  <p class="hint">Keyboard: Space starts or stops, R shuffles. Changing the algorithm or the number of bars stops the current run and reshuffles.</p>
</div>

<script>
(() => {
'use strict';

const $ = s => document.querySelector(s);
const canvas = $('#stage'), ctx = canvas.getContext('2d');
const css = getComputedStyle(document.documentElement);
const COLOR = {
  bar: css.getPropertyValue('--bar').trim(),
  cmp: css.getPropertyValue('--cmp').trim(),
  move: css.getPropertyValue('--move').trim(),
  pivot: css.getPropertyValue('--pivot').trim(),
  done: css.getPropertyValue('--done').trim(),
  band: css.getPropertyValue('--band').trim(),
  ink: css.getPropertyValue('--ink').trim(),
};

let a = [], n = 48, algo = 'bubble';
let running = false, stopReq = false, savedN = null;
let hl = {}, pivot = -1, range = null, sortedFlags = [];
const stats = { cmp: 0, mov: 0, shuf: 0, t0: 0, elapsed: 0 };

// ==ALGOS==
// Each algorithm is a generator. It changes the array `a` itself and yields
// small events that the runner turns into highlights and sounds:
//   ['c', i, j]  compare      ['s', i, j]  swap (already done)
//   ['w', i]     write        ['sh']       whole array shuffled
//   ['pv', i]    set pivot    ['rg', lo, hi] / ['rg'] set / clear range
function swap(i, j) { const t = a[i]; a[i] = a[j]; a[j] = t; }

function* bubble() {
  for (let i = 0; i < n - 1; i++) {
    let swapped = false;
    for (let j = 0; j < n - 1 - i; j++) {
      yield ['c', j, j + 1];
      if (a[j] > a[j + 1]) { swap(j, j + 1); swapped = true; yield ['s', j, j + 1]; }
    }
    sortedFlags[n - 1 - i] = true;
    if (!swapped) break;
  }
}

function* selection() {
  for (let i = 0; i < n - 1; i++) {
    let m = i;
    yield ['pv', m];
    for (let j = i + 1; j < n; j++) {
      yield ['c', m, j];
      if (a[j] < a[m]) { m = j; yield ['pv', m]; }
    }
    if (m !== i) { swap(i, m); yield ['s', i, m]; }
    sortedFlags[i] = true;
  }
  yield ['pv', -1];
}

function* mergeRec(lo, hi) {
  if (lo >= hi) return;
  const mid = (lo + hi) >> 1;
  yield* mergeRec(lo, mid);
  yield* mergeRec(mid + 1, hi);
  yield ['rg', lo, hi];
  const L = a.slice(lo, mid + 1), R = a.slice(mid + 1, hi + 1);
  let i = 0, j = 0, k = lo;
  while (i < L.length && j < R.length) {
    stats.cmp++;
    a[k] = (L[i] <= R[j]) ? L[i++] : R[j++];
    yield ['w', k++];
  }
  while (i < L.length) { a[k] = L[i++]; yield ['w', k++]; }
  while (j < R.length) { a[k] = R[j++]; yield ['w', k++]; }
}
function* merge() { yield* mergeRec(0, n - 1); yield ['rg']; }

function* quickRec(lo, hi) {
  if (lo > hi) return;
  if (lo === hi) { sortedFlags[lo] = true; return; }
  yield ['rg', lo, hi];
  const p = a[hi];
  yield ['pv', hi];
  let i = lo;
  for (let j = lo; j < hi; j++) {
    yield ['c', hi, j];
    if (a[j] < p) {
      if (i !== j) { swap(i, j); yield ['s', i, j]; }
      i++;
    }
  }
  if (i !== hi) { swap(i, hi); yield ['s', i, hi]; }
  sortedFlags[i] = true;
  yield ['pv', -1];
  yield* quickRec(lo, i - 1);
  yield* quickRec(i + 1, hi);
}
function* quick() { yield* quickRec(0, n - 1); yield ['rg']; }

function* bogo() {
  while (true) {
    let ok = true;
    for (let i = 0; i < n - 1; i++) {
      yield ['c', i, i + 1];
      if (a[i] > a[i + 1]) { ok = false; break; }
    }
    if (ok) return;
    for (let i = n - 1; i > 0; i--) swap(i, Math.floor(Math.random() * (i + 1)));
    yield ['sh'];
  }
}

const ALGOS = {
  bubble: { name: 'Bubble sort', fn: bubble, best: 'O(n)', avg: 'O(n\u00B2)', worst: 'O(n\u00B2)',
    note: 'Swaps neighbours that are out of order. The largest unsorted value drifts to the end on every pass.' },
  selection: { name: 'Selection sort', fn: selection, best: 'O(n\u00B2)', avg: 'O(n\u00B2)', worst: 'O(n\u00B2)',
    note: 'Scans for the smallest remaining value (purple), then swaps it into the next spot on the left.' },
  merge: { name: 'Merge sort', fn: merge, best: 'O(n log n)', avg: 'O(n log n)', worst: 'O(n log n)',
    note: 'Splits the array in halves, sorts each half, then merges them. The shaded band is the section being merged.' },
  quick: { name: 'Quick sort', fn: quick, best: 'O(n log n)', avg: 'O(n log n)', worst: 'O(n\u00B2)',
    note: 'Picks a pivot (purple, the last bar), moves smaller values to its left, then repeats on each side.' },
  bogo: { name: 'Bogo sort', fn: bogo, best: 'O(n)', avg: 'O(n \u00B7 n!)', worst: 'Unbounded',
    note: 'Checks if the array is sorted. If not, shuffles it at random and tries again. Limited to 8 bars; more would take far too long.' },
};
// ==END==

// ---------- Audio ----------
let actx = null, master = null, lastBeep = 0;
const soundEl = $('#sound'), volEl = $('#vol'), waveEl = $('#wave');

function ensureAudio() {
  if (!actx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    actx = new AC();
    const comp = actx.createDynamicsCompressor();
    master = actx.createGain();
    master.connect(comp);
    comp.connect(actx.destination);
    applyVolume();
  }
  if (actx.state === 'suspended') actx.resume();
}
function applyVolume() {
  if (master) master.gain.value = soundEl.checked ? Math.pow(volEl.value / 100, 2) : 0;
}
function beep(v, dur = 0.08) {
  if (!actx || !soundEl.checked || +volEl.value === 0) return;
  const t = actx.currentTime;
  if (t - lastBeep < 0.012) return;
  lastBeep = t;
  const freq = 140 * Math.pow(2, 4 * (v - 1) / Math.max(1, n - 1)); // about 140 Hz to 2240 Hz
  const type = waveEl.value;
  const peak = type === 'sine' ? 0.4 : type === 'triangle' ? 0.3 : 0.14;
  const o = actx.createOscillator(), g = actx.createGain();
  o.type = type;
  o.frequency.value = freq;
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(peak, t + 0.006);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g); g.connect(master);
  o.start(t);
  o.stop(t + dur + 0.03);
}
function arpeggio() {
  const count = Math.min(n, 8);
  for (let k = 0; k < count; k++) setTimeout(() => beep(a[k], 0.07), k * 28);
}

// ---------- Drawing ----------
let dpr = 1;
function resize() {
  const box = $('#stage-box');
  dpr = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, Math.round(box.clientWidth * dpr));
  canvas.height = Math.max(1, Math.round(box.clientHeight * dpr));
  draw();
}
function draw() {
  const w = canvas.width / dpr, h = canvas.height / dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (!a.length) return;
  const pad = 10, top = n <= 24 ? 26 : 10;
  const bw = (w - pad * 2) / n;
  const gap = n > 120 ? 0 : n > 60 ? 1 : 2;
  if (range) {
    ctx.fillStyle = COLOR.band;
    ctx.fillRect(pad + range[0] * bw, 0, (range[1] - range[0] + 1) * bw, h);
  }
  for (let i = 0; i < n; i++) {
    const bh = (a[i] / n) * (h - top - 6);
    const kind = hl[i];
    ctx.fillStyle = kind ? COLOR[kind]
      : sortedFlags[i] ? COLOR.done
      : i === pivot ? COLOR.pivot
      : COLOR.bar;
    const x = pad + i * bw + gap / 2;
    ctx.fillRect(x, h - bh - 4, Math.max(1, bw - gap), bh);
  }
  if (n <= 24) {
    ctx.fillStyle = COLOR.ink;
    ctx.textAlign = 'center';
    ctx.font = '600 ' + Math.min(15, bw * 0.45) + 'px system-ui, sans-serif';
    for (let i = 0; i < n; i++) {
      const bh = (a[i] / n) * (h - top - 6);
      ctx.fillText(a[i], pad + i * bw + bw / 2, h - bh - 9);
    }
  }
}

// ---------- UI helpers ----------
const sleep = ms => new Promise(r => setTimeout(r, ms));
const frame = () => new Promise(r => requestAnimationFrame(r));
const fmt = x => x.toLocaleString();

function updateStats() {
  $('#s-cmp').textContent = fmt(stats.cmp);
  $('#s-mov').textContent = fmt(stats.mov);
  $('#s-shuf').textContent = fmt(stats.shuf);
  $('#s-time').textContent = (stats.elapsed / 1000).toFixed(2) + ' s';
}
function resetStats() { stats.cmp = stats.mov = stats.shuf = stats.elapsed = 0; updateStats(); }
function status(msg) { $('#status').textContent = msg; }
function setUI() {
  const go = $('#go');
  go.textContent = running ? 'Stop' : 'Start';
  go.classList.toggle('stop', running);
}
function renderInfo() {
  const A = ALGOS[algo];
  $('#info-name').textContent = A.name;
  $('#info-note').textContent = A.note;
  $('#o-best').textContent = A.best;
  $('#o-avg').textContent = A.avg;
  $('#o-worst').textContent = A.worst;
  $('#shuf-box').hidden = algo !== 'bogo';
  document.querySelectorAll('#algos button').forEach(b =>
    b.setAttribute('aria-pressed', String(b.dataset.key === algo)));
}
function renderReadouts() {
  $('#o-size').textContent = n;
  $('#o-speed').textContent = speedEl.value <= 40 ? 'slow' : speedEl.value < 80 ? 'fast' : 'turbo';
  $('#o-vol').textContent = volEl.value + '%';
}

// ---------- Array and runner ----------
const sizeEl = $('#size'), speedEl = $('#speed');

async function halt() {
  if (!running) return;
  stopReq = true;
  while (running) await sleep(10);
  stopReq = false;
}
async function newArray() {
  await halt();
  a = Array.from({ length: n }, (_, i) => i + 1);
  for (let i = n - 1; i > 0; i--) swap(i, Math.floor(Math.random() * (i + 1)));
  sortedFlags = new Array(n).fill(false);
  hl = {}; pivot = -1; range = null;
  resetStats();
  status('Ready. Press Start.');
  renderReadouts();
  draw();
}
function isSorted() { for (let i = 0; i < n - 1; i++) if (a[i] > a[i + 1]) return false; return true; }

function pace() {
  const s = +speedEl.value;
  if (s <= 40) return { steps: 1, delay: 12 + 420 * Math.pow((40 - s) / 39, 2) };
  const cap = algo === 'bogo' ? 240 : Math.max(2, n / 2);
  return { steps: Math.max(1, Math.round(Math.pow((s - 40) / 60, 2) * cap)), delay: 0 };
}

const META = new Set(['pv', 'rg']);
function meta(ev) {
  if (ev[0] === 'pv') pivot = ev[1];
  else range = ev.length > 1 ? [ev[1], ev[2]] : null;
}
function apply(ev, sound) {
  switch (ev[0]) {
    case 'c': stats.cmp++; hl = { [ev[1]]: 'cmp', [ev[2]]: 'cmp' }; if (sound) beep(a[ev[2]]); break;
    case 's': stats.mov++; hl = { [ev[1]]: 'move', [ev[2]]: 'move' }; if (sound) beep(a[ev[1]]); break;
    case 'w': stats.mov++; hl = { [ev[1]]: 'move' }; if (sound) beep(a[ev[1]]); break;
    case 'sh': stats.shuf++; hl = {}; for (let i = 0; i < n; i++) hl[i] = 'move'; if (sound) arpeggio(); break;
  }
}

async function sweep() {
  hl = {}; pivot = -1; range = null;
  const d = Math.max(4, Math.min(30, 900 / n));
  for (let i = 0; i < n && !stopReq; i++) {
    sortedFlags[i] = true;
    beep(a[i], 0.1);
    draw();
    await sleep(d);
  }
}

async function run() {
  if (running) return;
  if (isSorted()) await newArray();
  ensureAudio();
  running = true; stopReq = false;
  sortedFlags = new Array(n).fill(false);
  resetStats();
  setUI();
  status('Sorting\u2026');
  stats.t0 = performance.now();
  const gen = ALGOS[algo].fn();
  let finished = false;

  while (!stopReq) {
    const { steps, delay } = pace();
    for (let k = 0; k < steps && !finished; k++) {
      let r = gen.next();
      while (!r.done && META.has(r.value[0])) { meta(r.value); r = gen.next(); }
      if (r.done) { finished = true; break; }
      apply(r.value, k === steps - 1);
    }
    stats.elapsed = performance.now() - stats.t0;
    draw();
    updateStats();
    if (finished) break;
    if (delay > 0) await sleep(delay); else await frame();
  }

  hl = {}; pivot = -1; range = null;
  if (finished && !stopReq) {
    await sweep();
    let msg = 'Sorted in ' + fmt(stats.cmp) + ' comparisons and ' + fmt(stats.mov) + ' moves';
    if (algo === 'bogo') msg = 'Sorted after ' + fmt(stats.shuf) + ' shuffles and ' + fmt(stats.cmp) + ' comparisons';
    status(msg + '.');
  } else {
    status('Stopped.');
  }
  running = false;
  setUI();
  draw();
  updateStats();
}

async function selectAlgo(key) {
  await halt();
  if (key === 'bogo' && algo !== 'bogo') {
    savedN = n; n = 5;
    sizeEl.min = 3; sizeEl.max = 8;
  } else if (key !== 'bogo' && algo === 'bogo') {
    n = savedN || 48;
    sizeEl.min = 8; sizeEl.max = 200;
  }
  sizeEl.value = n;
  algo = key;
  renderInfo();
  await newArray();
}

// ---------- Wire up ----------
const algoBox = $('#algos');
for (const key of Object.keys(ALGOS)) {
  const b = document.createElement('button');
  b.type = 'button';
  b.dataset.key = key;
  b.textContent = ALGOS[key].name;
  b.addEventListener('click', () => selectAlgo(key));
  algoBox.appendChild(b);
}
$('#go').addEventListener('click', () => { if (running) stopReq = true; else run(); });
$('#shuffle').addEventListener('click', () => newArray());
sizeEl.addEventListener('input', () => { n = +sizeEl.value; newArray(); });
speedEl.addEventListener('input', renderReadouts);
volEl.addEventListener('input', () => { applyVolume(); renderReadouts(); });
soundEl.addEventListener('change', applyVolume);
document.addEventListener('keydown', e => {
  if (e.target !== document.body) return;
  if (e.code === 'Space') { e.preventDefault(); if (running) stopReq = true; else run(); }
  else if (e.code === 'KeyR') newArray();
});
new ResizeObserver(resize).observe($('#stage-box'));

renderInfo();
newArray().then(resize);
})();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404, "Not found")

    def log_message(self, fmt, *args):
        pass  # keep the terminal quiet


def make_server(host, port):
    for p in range(port, port + 20):
        try:
            return ThreadingHTTPServer((host, p), Handler), p
        except OSError:
            continue
    raise SystemExit("No free port found between %d and %d." % (port, port + 19))


def main():
    parser = argparse.ArgumentParser(description="Sorting algorithm visualizer with sound.")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to start from (default 8000)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser tab")
    args = parser.parse_args()

    server, port = make_server(args.host, args.port)
    url = "http://%s:%d" % (args.host, port)
    print("Sorting visualizer running at %s  (Ctrl+C to quit)" % url)
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()