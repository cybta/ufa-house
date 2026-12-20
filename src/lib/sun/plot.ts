// The plot in plan metres (x right, z down the plan, as in the scene) and the shadows it casts.
import { rad, sunAt, sunDirPlan, type LocalDate, type SunPosition } from './solar';

export type XZ = [number, number];
type XYZ = [number, number, number];

export const PLOT: XZ[] = [[-23.95, -13.95], [-2.2, -13.95], [1.95, -12.4], [1.95, 15.95], [-23.95, 15.95]];
const HOUSE_FOOTPRINT = [-11.2, -0.2, -3.8, 9.2]; // outer walls x0, z0, x1, z1
const FENCE_H = 2.4;
const FENCE: [XZ, XZ][] = [
  [[-23.85, -13.9], [-2.2, -13.9]], [[-2.2, -13.9], [1.85, -12.4]], [[1.85, -12.4], [1.85, 15.85]],
  [[1.85, 15.85], [-23.85, 15.85]], [[-23.85, 15.85], [-23.85, -13.9]],
];

interface Solid { base: XZ[]; top: XYZ[]; planned?: boolean }
const box = (x0: number, z0: number, x1: number, z1: number, h: number, planned = false): Solid => {
  const c: XZ[] = [[x0, z0], [x1, z0], [x1, z1], [x0, z1]];
  return { base: c, top: c.map(([x, z]) => [x, h, z] as XYZ), planned };
};

// The shadow of a solid is the hull of its base and its projected top points
const SOLIDS: Solid[] = [
  { // House: walls, eaves at 5.4 m on 0.7 m overhangs, ridge at 8.4 m (from house-finished.glb)
    base: [[-11.2, -0.2], [-3.8, -0.2], [-3.8, 9.2], [-11.2, 9.2]],
    top: [[-11.9, 5.4, -0.8], [-2.4, 5.4, -0.8], [-2.4, 5.4, 9.8], [-11.9, 5.4, 9.8],
      [-7.5, 8.4, -0.8], [-7.5, 8.4, 9.8]],
  },
  box(-22.0, 12.0, -16.55, 14.3, 2.6), // workshop container
  box(-8.2, 11.0, -6.0, 14.6, 2.4, true), // planned greenhouse
];

// Planned trees from the garden plan: x, z, crown centre height, crown radius (m)
const TREES: [number, number, number, number][] = [
  [-13.5, -11.4, 6.0, 2.6], [-7.0, -11.6, 4.5, 1.8], [-13.8, -0.6, 3.0, 1.2], [0.6, 6.3, 2.5, 0.9],
  ...[-20.0, -16.8].flatMap(x => [-0.6, 3.4, 7.4].map(z => [x, z, 3.2, 1.6] as [number, number, number, number])),
];

function hull(points: XZ[]): XZ[] {
  const p = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o: XZ, a: XZ, b: XZ) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower: XZ[] = [], upper: XZ[] = [];
  for (const q of p) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], q) <= 0) lower.pop();
    lower.push(q);
  }
  for (const q of p.reverse()) {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], q) <= 0) upper.pop();
    upper.push(q);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}

export function insideConvex(poly: XZ[], x: number, z: number) {
  for (let i = 0; i < poly.length; i++) {
    const [ax, az] = poly[i], [bx, bz] = poly[(i + 1) % poly.length];
    if ((bx - ax) * (z - az) - (bz - az) * (x - ax) < 0) return false;
  }
  return true;
}

export function insidePolygon(poly: XZ[], x: number, z: number) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, zi] = poly[i], [xj, zj] = poly[j];
    if ((zi > z) !== (zj > z) && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}

// Shadow polygons on the ground (empty when the sun is down)
export function shadows(sun: SunPosition, withPlanned: boolean): XZ[][] {
  if (sun.elevation <= 0.5) return [];
  const [dx, dz] = sunDirPlan(sun.azimuth);
  const k = 1 / Math.tan(rad(sun.elevation));
  const cast = ([x, h, z]: XYZ): XZ => [x - dx * h * k, z - dz * h * k];
  const out: XZ[][] = [];
  for (const s of SOLIDS) {
    if (s.planned && !withPlanned) continue;
    out.push(hull([...s.base, ...s.top.map(cast)]));
  }
  for (const [a, b] of FENCE) {
    out.push(hull([a, b, cast([a[0], FENCE_H, a[1]]), cast([b[0], FENCE_H, b[1]])]));
  }
  if (withPlanned) {
    for (const [x, z, hc, r] of TREES) {
      const pts: XZ[] = [];
      for (let i = 0; i < 16; i++) for (const v of [-0.7, 0, 0.7]) {
        const a = (i * Math.PI) / 8, rr = r * Math.cos(Math.asin(v));
        pts.push(cast([x + rr * Math.cos(a), hc + r * v, z + rr * Math.sin(a)]));
      }
      out.push(hull(pts));
    }
  }
  return out;
}

export interface SunHoursGrid { xs: number[]; zs: number[]; cell: number; hours: number[][]; mask: boolean[][] }

// Hours of direct sun on a grid for one day
export function sunHoursGrid(date: LocalDate, withPlanned: boolean, cell = 0.5, stepMin = 10): SunHoursGrid {
  const xs: number[] = [], zs: number[] = [];
  for (let x = -23.95 + cell / 2; x < 1.95; x += cell) xs.push(x);
  for (let z = -13.95 + cell / 2; z < 15.95; z += cell) zs.push(z);
  const [hx0, hz0, hx1, hz1] = HOUSE_FOOTPRINT;
  const mask = zs.map(z => xs.map(x => insidePolygon(PLOT, x, z) && !(x > hx0 && x < hx1 && z > hz0 && z < hz1)));
  const hours = zs.map(() => xs.map(() => 0));
  for (let min = 0; min < 1440; min += stepMin) {
    const sun = sunAt(date, min + stepMin / 2);
    if (sun.elevation <= 0.5) continue;
    const polys = shadows(sun, withPlanned);
    const boxes = polys.map(p => {
      let a = Infinity, b = Infinity, c = -Infinity, e = -Infinity;
      for (const [x, z] of p) { a = Math.min(a, x); b = Math.min(b, z); c = Math.max(c, x); e = Math.max(e, z); }
      return [a, b, c, e];
    });
    for (let j = 0; j < zs.length; j++) for (let i = 0; i < xs.length; i++) {
      if (!mask[j][i]) continue;
      const x = xs[i], z = zs[j];
      let lit = true;
      for (let k = 0; k < polys.length && lit; k++) {
        const bb = boxes[k];
        if (x >= bb[0] && x <= bb[2] && z >= bb[1] && z <= bb[3] && insideConvex(polys[k], x, z)) lit = false;
      }
      if (lit) hours[j][i] += stepMin / 60;
    }
  }
  return { xs, zs, cell, hours, mask };
}
