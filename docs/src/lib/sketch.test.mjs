import assert from 'node:assert/strict';
import test from 'node:test';
import {
  BANDWIDTH,
  DEFAULT_PRESET,
  GPU_CLASSES,
  INTERCONNECTS,
  MODELS,
  PRESETS,
  TIERS,
  batchThroughput,
  expectedTokensPerPass,
  passTime,
  place,
  samplePass,
} from './placement.mjs';
import { POOL, POSTERS, SCENARIOS, SOLO, cue, frame, reply, storySvg } from './story.mjs';

test('placement keeps every layer and never overfills a machine', () => {
  for (const model of Object.values(MODELS)) {
    for (const capacityGB of [0, 2, 8, 24, 128]) {
      const machines = ['vram', 'unified', 'ram'].map((tier) => ({ tier, capacityGB }));
      const { fit, counts, layerGB } = place(model, machines);
      for (const split of [fit, counts]) {
        assert.equal(TIERS.reduce((sum, tier) => sum + split[tier], 0), model.layers);
        for (const { tier } of machines) assert.ok(split[tier] * layerGB <= Math.max(0, capacityGB - 2) + 1e-6);
      }
    }
  }
});

test('a dense model that does not fit is read whole from the SSD on every pass', () => {
  for (const [id, preset] of Object.entries(PRESETS)) {
    const machines = ['vram', 'unified', 'ram'].map((tier) => ({ tier, capacityGB: preset[tier] }));
    for (const model of Object.values(MODELS).filter(({ kind }) => kind === 'dense')) {
      const plan = place(model, machines);
      const pass = passTime(plan, 0.001);
      if (plan.fit.ssd === 0) {
        assert.deepEqual(plan.counts, plan.fit, `${id} ${model.label}`);
        assert.equal(pass.readBytes.ssd, 0);
      } else {
        assert.deepEqual(plan.counts, { vram: 0, unified: 0, ram: 0, ssd: model.layers }, `${id} ${model.label}`);
        assert.ok(Math.abs(pass.readBytes.ssd - model.weightGB) < 1e-6);
        assert.equal(pass.hops, 0); // One streaming worker takes the whole model.
      }
    }
  }
});

test('two layers too many cost the home setup a full read of the 70B model', () => {
  const at = (ram) => place(MODELS['70b'], [
    { tier: 'vram', capacityGB: PRESETS.home.vram },
    { tier: 'unified', capacityGB: PRESETS.home.unified },
    { tier: 'ram', capacityGB: ram },
  ]);
  const over = at(PRESETS.home.ram);
  assert.equal(over.fit.ssd, 2);
  assert.ok(passTime(over).total > 6);
  assert.ok(passTime(at(PRESETS.home.ram + 2)).total < 0.2);
});

test('the simulator starts on the LAN pool, where 70B fits and a pass takes about 47 ms', () => {
  assert.equal(DEFAULT_PRESET, 'lan');
  const rig = PRESETS[DEFAULT_PRESET];
  const plan = place(MODELS['70b'], ['vram', 'unified', 'ram'].map((tier) => ({ tier, capacityGB: rig[tier] })));
  assert.equal(plan.counts.ssd, 0);
  const pass = passTime(plan, INTERCONNECTS[rig.interconnect].hopMs / 1000, { vramBw: GPU_CLASSES[rig.gpuClass].bw });
  assert.equal(Math.round(pass.total * 1000), 47);
});

test('an oversized MoE reads only the active share of the experts left on the SSD', () => {
  const moe = MODELS['235b-moe'];
  const plan = place(moe, [{ tier: 'ram', capacityGB: 64 }]);
  assert.ok(plan.counts.ram > 0 && plan.counts.ssd > 0);
  assert.deepEqual(plan.counts, plan.fit);
  const share = plan.counts.ssd / moe.layers;
  assert.ok(Math.abs(passTime(plan).readBytes.ssd - share * moe.activeGB) < 1e-6);
});

test('pass time is bytes over bandwidth plus one hop per boundary', () => {
  const pass = passTime({ layerGB: 1, counts: { vram: 6, unified: 0, ram: 0, ssd: 7 } }, 0.01);
  assert.equal(pass.hops, 2);
  assert.ok(Math.abs(pass.total - (6 / BANDWIDTH.vram + 1 + 0.02)) < 1e-9);
});

test('405B on H200 tensor-parallel beats home NVMe by orders of magnitude', () => {
  const model = MODELS['405b'];
  const homePlan = place(model, [
    { tier: 'vram', capacityGB: PRESETS.home.vram },
    { tier: 'unified', capacityGB: PRESETS.home.unified },
    { tier: 'ram', capacityGB: PRESETS.home.ram },
  ]);
  const homePass = passTime(homePlan, INTERCONNECTS.lan10g.hopMs / 1000);
  const h200Plan = place(model, [{ tier: 'vram', capacityGB: PRESETS.h200.vram }]);
  const h200Pass = passTime(h200Plan, INTERCONNECTS.nvlink.hopMs / 1000, {
    vramBw: GPU_CLASSES.h200.bw,
    parallel: 'tp',
    tpWays: 8,
    allReduceMsPerLayer: INTERCONNECTS.nvlink.allReduceMsPerLayer,
  });
  assert.equal(h200Plan.counts.ssd, 0);
  assert.ok(homePass.total > 34); // 243 GB at 7 GB/s
  assert.ok(h200Pass.total < 0.02);
  assert.ok(batchThroughput(1 / h200Pass.total, 8) > 4 / h200Pass.total);
});

test('MoE reads only active weight share per token', () => {
  const moe = MODELS['235b-moe'];
  const plan = place(moe, [{ tier: 'vram', capacityGB: 256 }]);
  const pass = passTime(plan, 0, { vramBw: 900 });
  assert.ok(Math.abs(pass.readBytes.vram - moe.activeGB) < 1e-6);
});

test('random passes settle on (1 - a^(k+1)) / (1 - a)', () => {
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const runs = 40000;
  let sum = 0;
  for (let i = 0; i < runs; i++) sum += samplePass(0.78, 4, random);
  assert.ok(Math.abs(sum / runs - expectedTokensPerPass(0.78, 4)) < 0.03);
});

test('every 6-beat story frame is finite and the visible packet never jumps', () => {
  assert.equal(POSTERS.length, 6);
  for (const scenario of Object.keys(SCENARIOS)) {
    let last;
    for (let step = 0; step < 1200; step++) {
      const P = step / 200;
      const patches = frame(P, P * 3, scenario);
      assert.doesNotMatch(JSON.stringify(patches), /NaN|null|undefined/, `scenario=${scenario} P=${P}`);
      const { transform, opacity } = patches['st-packet'];
      const [x, y] = transform.match(/-?[\d.]+/g).map(Number);
      if (opacity > 0 && last) {
        assert.ok(Math.hypot(x - last[0], y - last[1]) < 30, `packet jumps at scenario=${scenario} P=${P}`);
      }
      last = opacity > 0 ? [x, y] : undefined;
    }
  }
});

test('the story labels match the layer counts they describe', () => {
  assert.equal(SOLO.counts.ssd, SOLO.layers); // "All 80 layers, read for every word"
  assert.equal(POOL.counts.ssd, 0); // "All 80 layers fit in memory"
});

test('the words follow the picture, and the meter only moves forward', () => {
  POSTERS.forEach((P, i) => assert.equal(cue(P).beat, i, `poster ${i}`));
  assert.deepEqual(cue(0), { beat: 0, progress: 0 });
  assert.deepEqual(cue(6), { beat: 5, progress: 1 });
  let last = 0;
  for (let step = 0; step <= 1200; step++) {
    const { beat, progress } = cue(step / 200);
    assert.ok(progress >= 0 && progress <= 1);
    assert.ok(beat + progress >= last - 1e-9 && beat + progress - last < 0.02, `meter jumps at P=${step / 200}`);
    last = beat + progress;
  }
});

test('every patched id exists in the markup for both everyday and coding scenarios', () => {
  for (const scenario of Object.keys(SCENARIOS)) {
    const ids = new Set([...storySvg(0, 0, scenario).matchAll(/ id="([^"]+)"/g)].map((m) => m[1]));
    for (const P of POSTERS) {
      for (const id of Object.keys(frame(P, 0.4, scenario))) {
        assert.ok(ids.has(id), `${scenario}: missing id ${id}`);
      }
    }
  }
  assert.match(reply(5.99, 'everyday'), /rent\.$/);
  assert.match(reply(5.99, 'coding'), /Header>$/);
});

test('mono labels fit their chips at the largest size, in both scenarios', () => {
  const CHAR = 15 * 0.6; // JetBrains Mono advances 0.6 em, and narrow screens use 15px.
  for (const { prompt, drafts, corrected, opening, reply: full } of Object.values(SCENARIOS)) {
    assert.ok(prompt.length * CHAR <= 176 - 2 * 14, prompt);
    for (const word of [...drafts, corrected]) assert.ok(word.length * CHAR <= 76 - 2 * 6, word);
    assert.ok(full.startsWith(opening), full);
  }
});
