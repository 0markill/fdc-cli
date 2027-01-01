import assert from 'node:assert/strict';
import test from 'node:test';
import { BANDWIDTH, MODELS, TIERS, expectedTokensPerPass, passTime, place, samplePass } from './placement.mjs';
import { POSTERS, frame, reply, storySvg } from './story.mjs';

test('placement keeps every layer and never overfills a machine', () => {
  for (const model of Object.values(MODELS)) {
    for (const capacityGB of [0, 2, 8, 24, 128]) {
      const machines = ['vram', 'unified', 'ram'].map((tier) => ({ tier, capacityGB }));
      const { counts, layerGB } = place(model, machines);
      assert.equal(TIERS.reduce((sum, tier) => sum + counts[tier], 0), model.layers);
      for (const { tier } of machines) assert.ok(counts[tier] * layerGB <= Math.max(0, capacityGB - 2) + 1e-6);
    }
  }
});

test('pass time is bytes over bandwidth plus one hop per boundary', () => {
  const pass = passTime({ layerGB: 1, counts: { vram: 6, unified: 0, ram: 0, ssd: 7 } }, 0.01);
  assert.equal(pass.hops, 2);
  assert.ok(Math.abs(pass.total - (6 / BANDWIDTH.vram + 1 + 0.02)) < 1e-9);
});

test('random passes settle on (1 - a^(k+1)) / (1 - a)', () => {
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const runs = 40000;
  let sum = 0;
  for (let i = 0; i < runs; i++) sum += samplePass(0.78, 4, random);
  assert.ok(Math.abs(sum / runs - expectedTokensPerPass(0.78, 4)) < 0.03);
});

test('every story frame is finite and the visible packet never jumps', () => {
  let last;
  for (let step = 0; step < 1000; step++) {
    const P = step / 200;
    const patches = frame(P, P * 3);
    assert.doesNotMatch(JSON.stringify(patches), /NaN|null|undefined/, `P=${P}`);
    const { transform, opacity } = patches['st-packet'];
    const [x, y] = transform.match(/-?[\d.]+/g).map(Number);
    if (opacity > 0 && last) assert.ok(Math.hypot(x - last[0], y - last[1]) < 30, `packet jumps at P=${P}`);
    last = opacity > 0 ? [x, y] : undefined;
  }
});

test('every patched id exists in the markup', () => {
  const ids = new Set([...storySvg(0).matchAll(/ id="([^"]+)"/g)].map((m) => m[1]));
  for (const P of POSTERS) for (const id of Object.keys(frame(P))) assert.ok(ids.has(id), id);
  assert.match(reply(4.99), /Header>$/);
});
