// First-principles placement sketch shared by the landing page and the bench.
// Illustrative maths (Q4_K_M weights), separate from FDC's runtime scheduler.

export const MODELS = {
  '8b': { label: '8B', layers: 32, weightGB: 5.2 },
  '32b': { label: '32B', layers: 64, weightGB: 19.8 },
  '70b': { label: '70B', layers: 80, weightGB: 42.5 },
  '405b': { label: '405B', layers: 126, weightGB: 243 },
};

export const TIERS = ['vram', 'unified', 'ram', 'ssd'];

/** Assumed read bandwidth in GB/s. The bench prints these beside its results. */
export const BANDWIDTH = { vram: 600, unified: 400, ram: 80, ssd: 7 };

/**
 * Fill machines in order with contiguous layers. The rest stream from SSD.
 * @param {{ layers: number, weightGB: number }} model
 * @param {Array<{ tier: string, capacityGB: number }>} machines one per tier
 * @param {number} reserveGB memory each machine keeps back for KV and scratch
 */
export function place(model, machines, reserveGB = 2) {
  const layerGB = model.weightGB / model.layers;
  const counts = { vram: 0, unified: 0, ram: 0, ssd: model.layers };
  for (const { tier, capacityGB } of machines) {
    const fit = Math.floor(Math.max(0, capacityGB - reserveGB) / layerGB + 1e-6);
    counts[tier] = Math.min(counts.ssd, fit);
    counts.ssd -= counts[tier];
  }
  return { layerGB, counts };
}

/**
 * Floor on one forward pass: each layer is read once from where it lives, and
 * each machine boundary adds a network hop. Result is in seconds.
 */
export function passTime({ layerGB, counts }, hopSeconds = 0) {
  const read = Object.fromEntries(TIERS.map((tier) => [tier, (counts[tier] * layerGB) / BANDWIDTH[tier]]));
  // RAM and SSD layers run on the same server. The last machine replies to the first.
  const machines = [counts.vram, counts.unified, counts.ram + counts.ssd].filter(Boolean).length;
  const hops = machines > 1 ? machines : 0;
  const link = hops * hopSeconds;
  return { read, hops, link, total: TIERS.reduce((sum, tier) => sum + read[tier], link) };
}

/** Expected tokens per verify pass: (1 - alpha^(k+1)) / (1 - alpha). */
export function expectedTokensPerPass(alpha, k) {
  return alpha >= 1 ? k + 1 : (1 - alpha ** (k + 1)) / (1 - alpha);
}

/** One random pass: accept drafts until the first miss, then add the target's own token. */
export function samplePass(alpha, k, random = Math.random) {
  let accepted = 0;
  while (accepted < k && random() < alpha) accepted++;
  return accepted + 1;
}
