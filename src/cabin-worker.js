import { buildCabinShapes } from './cabin-shapes.js';

onmessage = (e) => {
  const parts = buildCabinShapes(e.data);
  postMessage(parts, Object.values(parts).flatMap((p) => [p.position, p.normal, p.ao, p.extra, p.index].filter(Boolean).map((a) => a.buffer)));
};
