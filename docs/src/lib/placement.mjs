// First-principles placement and throughput sketch shared by the landing page and the bench.
// Illustrative maths (Q4_K_M weights), separate from FDC's runtime scheduler.

export const MODELS = {
  '8b': { label: '8B', layers: 32, weightGB: 5.2, activeGB: 5.2, kind: 'dense' },
  '32b': { label: '32B', layers: 64, weightGB: 19.8, activeGB: 19.8, kind: 'dense' },
  '70b': { label: '70B', layers: 80, weightGB: 42.5, activeGB: 42.5, kind: 'dense' },
  '235b-moe': { label: '235B MoE', layers: 94, weightGB: 132, activeGB: 12.8, kind: 'moe' },
  '405b': { label: '405B', layers: 126, weightGB: 243, activeGB: 243, kind: 'dense' },
};

export const TIERS = ['vram', 'unified', 'ram', 'ssd'];

/** Assumed read bandwidth in GB/s (kept flat for landing page / test back-compat). */
export const BANDWIDTH = { vram: 600, unified: 400, ram: 80, ssd: 7 };

export const GPU_CLASSES = {
  entry: { label: '600 GB/s (24 GB class)', bw: 600 },
  gddr6x: { label: '900 GB/s (3090/4090)', bw: 900 },
  rtx5090: { label: '1,790 GB/s (5090)', bw: 1790 },
  h200: { label: '3,350 GB/s (H100/H200)', bw: 3350 },
};

export const UNIFIED_CLASSES = {
  m_pro: { label: '400 GB/s (M3/M4 Max)', bw: 400 },
  m_max: { label: '546 GB/s (M4 Max)', bw: 546 },
  m_ultra: { label: '800 GB/s (M2/M3 Ultra)', bw: 800 },
};

export const NVME_CLASSES = {
  gen4: { label: '7 GB/s (Gen4 NVMe)', bw: 7 },
  gen5: { label: '14 GB/s (Gen5 NVMe)', bw: 14 },
  raid0: { label: '28 GB/s (2× Gen5 RAID0)', bw: 28 },
};

export const INTERCONNECTS = {
  lan10g: { label: '10G LAN', hopMs: 1.0, allReduceMsPerLayer: 0.45 },
  roce100g: { label: '100G RoCE', hopMs: 0.15, allReduceMsPerLayer: 0.04 },
  nvlink: { label: 'NVLink', hopMs: 0.02, allReduceMsPerLayer: 0.008 },
};

export const PRESETS = {
  home: {
    label: 'Home setup',
    vram: 24,
    unified: 16,
    ram: 8,
    gpuClass: 'entry',
    unifiedClass: 'm_pro',
    nvmeClass: 'gen4',
    interconnect: 'lan10g',
    parallel: 'pp',
    tpWays: 1,
    batch: 1,
    scaleGB: 128,
  },
  lan: {
    label: 'LAN pool',
    vram: 48,
    unified: 64,
    ram: 64,
    gpuClass: 'gddr6x',
    unifiedClass: 'm_max',
    nvmeClass: 'gen4',
    interconnect: 'lan10g',
    parallel: 'pp',
    tpWays: 2,
    batch: 2,
    scaleGB: 128,
  },
  'spot-8x': {
    label: '8× Spot GPU (TP)',
    vram: 256,
    unified: 0,
    ram: 64,
    gpuClass: 'gddr6x',
    unifiedClass: 'm_pro',
    nvmeClass: 'gen5',
    interconnect: 'roce100g',
    parallel: 'tp',
    tpWays: 8,
    batch: 4,
    scaleGB: 320,
  },
  h200: {
    label: '8× H200 node',
    vram: 1024,
    unified: 0,
    ram: 256,
    gpuClass: 'h200',
    unifiedClass: 'm_ultra',
    nvmeClass: 'raid0',
    interconnect: 'nvlink',
    parallel: 'tp',
    tpWays: 8,
    batch: 8,
    scaleGB: 1024,
  },
  'spot-nvme': {
    label: 'Spot + Gen5 NVMe',
    vram: 64,
    unified: 32,
    ram: 64,
    gpuClass: 'gddr6x',
    unifiedClass: 'm_max',
    nvmeClass: 'gen5',
    interconnect: 'roce100g',
    parallel: 'pp',
    tpWays: 2,
    batch: 1,
    scaleGB: 256,
  },
};

/** The rig the simulator starts on. */
export const DEFAULT_PRESET = 'lan';

/**
 * Fill machines in order with contiguous layers. `fit` is how many layers each machine has
 * room for, with the leftovers under `ssd`. `counts` is where each pass reads them from.
 *
 * The two differ when a dense model doesn't fit. FDC then gives the whole model to one
 * streaming worker, which keeps two layers in memory at a time and rereads every layer from
 * the SSD on every pass. Memory that could have held some of the layers doesn't help.
 *
 * A mixture-of-experts model streams only its experts and caches the recent ones, so the
 * leftovers stand in for cache misses.
 * ponytail: assumes experts are used evenly and all free memory caches them. Model one
 * worker's cache size if MoE estimates need to be tighter.
 * @param {{ layers: number, weightGB: number, activeGB?: number, kind?: string }} model
 * @param {Array<{ tier: string, capacityGB: number }>} machines one per tier
 * @param {number} reserveGB memory each machine keeps back for KV and scratch
 */
export function place(model, machines, reserveGB = 2) {
  const layerGB = model.weightGB / model.layers;
  const activeRatio = model.activeGB ? Math.min(1, model.activeGB / model.weightGB) : 1;
  const fit = { vram: 0, unified: 0, ram: 0, ssd: model.layers };
  for (const { tier, capacityGB } of machines) {
    const reserve = capacityGB > 0 ? reserveGB : 0;
    const room = Math.floor(Math.max(0, capacityGB - reserve) / layerGB + 1e-6);
    fit[tier] = Math.min(fit.ssd, room);
    fit.ssd -= fit[tier];
  }
  const streamsWhole = fit.ssd > 0 && model.kind !== 'moe';
  const counts = streamsWhole ? { vram: 0, unified: 0, ram: 0, ssd: model.layers } : fit;
  return { layerGB, activeRatio, layers: model.layers, fit, counts };
}

/**
 * Floor on one forward pass: each active layer weight is read once from where it lives,
 * optionally split across TP GPUs (adding per-layer all-reduce overhead), and each
 * machine boundary adds a network hop. Result is in seconds.
 */
export function passTime({ layerGB, counts, activeRatio = 1, layers }, hopSeconds = 0, options = {}) {
  const bw = {
    vram: options.vramBw ?? BANDWIDTH.vram,
    unified: options.unifiedBw ?? BANDWIDTH.unified,
    ram: options.ramBw ?? BANDWIDTH.ram,
    ssd: options.ssdBw ?? BANDWIDTH.ssd,
  };
  const parallel = options.parallel === 'tp' ? 'tp' : 'pp';
  const tpWays = parallel === 'tp' ? Math.max(1, Math.round(options.tpWays ?? 1)) : 1;
  const allReduceSeconds = (options.allReduceMsPerLayer ?? 0) / 1000;

  const readBytes = Object.fromEntries(
    TIERS.map((tier) => [tier, counts[tier] * layerGB * activeRatio]),
  );
  const read = Object.fromEntries(
    TIERS.map((tier) => {
      const effectiveBw = tier === 'vram' && tpWays > 1 ? bw.vram * tpWays : bw[tier];
      return [tier, readBytes[tier] / effectiveBw];
    }),
  );

  // RAM and SSD layers run on the same server. The last machine replies to the first.
  const machines = [counts.vram, counts.unified, counts.ram + counts.ssd].filter(Boolean).length;
  const hops = machines > 1 ? machines : 0;
  const totalLayers = layers ?? TIERS.reduce((sum, tier) => sum + counts[tier], 0);
  const allReduceLayers = parallel === 'tp' && tpWays > 1 && counts.vram > 0 ? counts.vram : 0;
  const allReduce = allReduceLayers * 2 * allReduceSeconds;
  const link = hops * hopSeconds + allReduce;
  const total = TIERS.reduce((sum, tier) => sum + read[tier], link);

  const parts = [
    ['GPU memory', read.vram, 'vram'],
    ['unified memory', read.unified, 'unified'],
    ['RAM', read.ram, 'ram'],
    ['NVMe', read.ssd, 'ssd'],
    [allReduce > hops * hopSeconds ? 'GPU sync' : 'the network', link, 'link'],
  ];
  const [bottleneckName, bottleneckTime, bottleneckTier] = parts.reduce((a, b) => (b[1] > a[1] ? b : a));

  return {
    read,
    readBytes,
    hops,
    allReduce,
    allReduceLayers,
    totalLayers,
    link,
    total,
    tpWays,
    bottleneckName,
    bottleneckTier,
    bottleneckShare: total > 0 ? bottleneckTime / total : 0,
  };
}

/**
 * Aggregate decode throughput for `batch` concurrent requests sharing the same weights.
 * Bandwidth-bound decode amortizes weight reads across requests, with a modest KV/compute tax.
 */
export function batchThroughput(singleUserRate, batch = 1) {
  const b = Math.max(1, Math.round(batch));
  if (b === 1) return singleUserRate;
  const efficiency = 1 / (1 + 0.04 * (b - 1));
  return singleUserRate * b * efficiency;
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
