// Shared first-principles placement sketch for the FDC docs & simulator.
// This is an illustrative model (Q4_K_M weights, FP16 KV pages), not FDC's
// runtime scheduler.

export const MODELS = {
  '8b': { id: '8b', label: '8B', layers: 32, weightGB: 5.2, kvPer4kGB: 0.5 },
  '32b': { id: '32b', label: '32B', layers: 64, weightGB: 19.8, kvPer4kGB: 1.6 },
  '70b': { id: '70b', label: '70B', layers: 80, weightGB: 42.5, kvPer4kGB: 2.5 },
  '405b': { id: '405b', label: '405B', layers: 126, weightGB: 243.0, kvPer4kGB: 6.4 },
};

export const MEMORY_COLORS = {
  vram: 'var(--fdc-vram)',
  unified: 'var(--fdc-unified)',
  ram: 'var(--fdc-ram)',
  ssd: 'url(#fdc-ssd-hatch)',
};

/**
 * Place layers greedily across ordered machines (fastest tier first).
 * Any layer that does not fit in machine memory streams from SSD.
 * @param {{ layers: number, weightGB: number, kvPer4kGB: number }} model
 * @param {Array<{ id: string, label: string, tier: 'vram'|'unified'|'ram', capacityGB: number }>} machines
 * @param {number} reserveGB
 */
export function place(model, machines, reserveGB = 2) {
  const layerGB = model.weightGB / model.layers;
  const assignments = machines.map((m) => ({
    ...m,
    usableGB: Math.max(0, m.capacityGB - reserveGB),
    usedGB: 0,
    layers: [],
  }));
  const ssdLayers = [];

  for (let i = 0; i < model.layers; i++) {
    const slot = assignments.find((m) => m.usedGB + layerGB <= m.usableGB + 1e-6);
    if (slot) {
      slot.layers.push(i);
      slot.usedGB += layerGB;
    } else {
      ssdLayers.push(i);
    }
  }

  const ssdGB = ssdLayers.length * layerGB;
  // Illustrative single-token read time assuming 7 GB/s NVMe sequential read.
  const estSsdSecPerToken = ssdGB > 0 ? ssdGB / 7.0 : 0;

  return {
    layerGB,
    assignments,
    ssdLayers,
    ssdGB,
    estSsdSecPerToken,
    residentLayers: model.layers - ssdLayers.length,
  };
}

/**
 * Exact geometric expected tokens verified per target forward pass:
 * E[tokens/pass] = (1 - alpha^(k+1)) / (1 - alpha)
 */
export function expectedTokensPerPass(alpha, k = 4) {
  const a = Math.min(0.9999, Math.max(0, alpha));
  if (Math.abs(1 - a) < 1e-6) return k + 1;
  return (1 - Math.pow(a, k + 1)) / (1 - a);
}
