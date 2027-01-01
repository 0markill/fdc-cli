// Renders landing-story frames to PNG without a browser, to review each beat.
// Usage: node scripts/render-story.mjs OUT_DIR [light] [narrow] [P ...]
import { mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { POSTERS, VIEW, storySvg } from '../src/lib/story.mjs';

const [out, ...args] = process.argv.slice(2);
if (!out) throw new Error('usage: node scripts/render-story.mjs OUT_DIR [light] [narrow] [P ...]');
const light = args.includes('light');
const narrow = args.includes('narrow');
const beats = args.map(Number).filter(Number.isFinite);

const css = readFileSync(new URL('../src/styles/custom.css', import.meta.url), 'utf8');
const split = css.indexOf(":root[data-theme='light']");
const tokens = (block) => Object.fromEntries([...block.matchAll(/(--fdc-[\w-]+):\s*(#\w+)/g)].map((m) => [m[1], m[2]]));
const palette = { ...tokens(css.slice(0, split)), ...(light && tokens(css.slice(split, css.indexOf('}', split)))) };
const [l, s, c] = narrow ? [18, 16, 15] : [16, 14, 14];
const style = `.st-l{font:700 ${l}px Archivo,Helvetica,sans-serif}.st-s{font:500 ${s}px Archivo,Helvetica,sans-serif}.st-c{font:600 ${c}px Menlo,monospace}`;

mkdirSync(out, { recursive: true });
for (const P of beats.length ? beats : POSTERS) {
  const body = storySvg(P, 0.4).replace(/var\((--fdc-[\w-]+)\)/g, (_, name) => {
    if (!palette[name]) throw new Error(`undefined token ${name}`);
    return palette[name];
  });
  if (/NaN|undefined/.test(body)) throw new Error(`bad value at P=${P}`);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${VIEW.w} ${VIEW.h}" width="${VIEW.w}" height="${VIEW.h}"><style>${style}</style><rect width="100%" height="100%" fill="${palette['--fdc-ground-alt']}"/>${body}</svg>`;
  await sharp(Buffer.from(svg)).png().toFile(join(out, `${light ? 'light' : 'dark'}${narrow ? '-narrow' : ''}-${P.toFixed(2)}.png`));
}
