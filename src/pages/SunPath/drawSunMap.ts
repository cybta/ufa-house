// Draws the plot map: plan image, sun-hours, shadows, sun paths, sunrise/sunset rays, compass.
import { SITE } from '../../lib/sun/site';
import { fmtTime, rad, sunAt, sunDay, sunDirPlan, sunTrack, type LocalDate } from '../../lib/sun/solar';
import { shadows, type SunHoursGrid, type XZ } from '../../lib/sun/plot';

export const PLAN_BOUNDS: [number, number, number, number] = [-26, -16.5, 30.5, 35]; // x, z, w, h (m)
const CENTER: XZ = [-11, 1];
const RING = 19, VIEW = 42;

export interface MapOptions {
  date: LocalDate;
  minutes: number;
  trueNorth: boolean;
  showShadows: boolean;
  showPlanned: boolean;
  showPaths: boolean;
  grid: SunHoursGrid | null;
  plan: HTMLImageElement | null;
}

const HOUR_STOPS: [number, number[]][] = [
  [0, [44, 62, 107]], [3, [63, 127, 166]], [6, [125, 187, 140]], [9, [242, 193, 78]], [12, [255, 241, 168]],
];
export const HOURS_GRADIENT = 'linear-gradient(90deg, #2c3e6b, #3f7fa6, #7dbb8c, #f2c14e, #fff1a8)';
function hoursColor(h: number) {
  for (let i = 1; i < HOUR_STOPS.length; i++) {
    const [h1, c1] = HOUR_STOPS[i], [h0, c0] = HOUR_STOPS[i - 1];
    if (h <= h1 || i === HOUR_STOPS.length - 1) {
      const t = Math.min(1, Math.max(0, (h - h0) / (h1 - h0)));
      return `rgb(${c0.map((v, k) => Math.round(v + (c1[k] - v) * t)).join(',')})`;
    }
  }
  return '#000';
}

const ringPoint = (az: number, el: number): XZ => {
  const [dx, dz] = sunDirPlan(az), r = RING * (1 - Math.max(0, el) / 90);
  return [CENTER[0] + dx * r, CENTER[1] + dz * r];
};

function setWorld(c: CanvasRenderingContext2D, w: number, h: number, dpr: number, trueNorth: boolean) {
  const s = Math.min(w, h) / VIEW;
  c.setTransform(dpr, 0, 0, dpr, 0, 0);
  c.translate(w / 2, h / 2);
  c.scale(s, s);
  if (trueNorth) c.rotate(rad(SITE.planNorthBearing));
  c.translate(-CENTER[0], -CENTER[1]);
  return s;
}

// Returns the world -> CSS-pixel matrix (for hover lookups)
export function drawSunMap(canvas: HTMLCanvasElement, shadowCanvas: HTMLCanvasElement, o: MapOptions): DOMMatrix {
  const ctx = canvas.getContext('2d')!;
  const dpr = window.devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) { canvas.width = w * dpr; canvas.height = h * dpr; }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const s = setWorld(ctx, w, h, dpr, o.trueNorth);
  const world = new DOMMatrix().scale(1 / dpr, 1 / dpr).multiply(ctx.getTransform());
  const toScreen = (x: number, z: number): XZ => { const p = world.transformPoint(new DOMPoint(x, z)); return [p.x, p.y]; };
  const px = 1 / s;
  if (o.plan?.complete) ctx.drawImage(o.plan, ...PLAN_BOUNDS);

  const sun = sunAt(o.date, o.minutes);
  if (o.grid) {
    const g = o.grid;
    ctx.globalAlpha = 0.58;
    g.zs.forEach((z, j) => g.xs.forEach((x, i) => {
      if (!g.mask[j][i]) return;
      ctx.fillStyle = hoursColor(g.hours[j][i]);
      ctx.fillRect(x - g.cell / 2, z - g.cell / 2, g.cell + px, g.cell + px);
    }));
    ctx.globalAlpha = 1;
  }
  if (o.showShadows && sun.elevation > 0.5) {
    shadowCanvas.width = canvas.width; shadowCanvas.height = canvas.height;
    const sc = shadowCanvas.getContext('2d')!;
    setWorld(sc, w, h, dpr, o.trueNorth);
    sc.fillStyle = '#101828';
    for (const poly of shadows(sun, o.showPlanned)) {
      sc.beginPath();
      poly.forEach(([x, z], i) => (i ? sc.lineTo(x, z) : sc.moveTo(x, z)));
      sc.closePath(); sc.fill();
    }
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 0.42;
    ctx.drawImage(shadowCanvas, 0, 0); ctx.restore();
  }
  if (sun.elevation <= 0.5) { // night tint
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = 'rgba(20,28,60,.35)';
    ctx.fillRect(0, 0, canvas.width, canvas.height); ctx.restore();
  }

  // Elevation rings (0, 30, 60 degrees) and the sun paths
  ctx.lineWidth = px;
  for (const el of [0, 30, 60]) {
    ctx.strokeStyle = el ? 'rgba(60,50,40,.18)' : 'rgba(60,50,40,.45)';
    ctx.beginPath(); ctx.arc(CENTER[0], CENTER[1], RING * (1 - el / 90), 0, 2 * Math.PI); ctx.stroke();
  }
  const drawPath = (pts: ReturnType<typeof sunTrack>, style: string, width: number) => {
    ctx.strokeStyle = style; ctx.lineWidth = width * px; ctx.beginPath();
    let on = false;
    for (const p of pts) {
      if (p.elevation <= 0) { on = false; continue; }
      const [x, z] = ringPoint(p.azimuth, p.elevation);
      if (on) ctx.lineTo(x, z); else ctx.moveTo(x, z);
      on = true;
    }
    ctx.stroke();
  };
  if (o.showPaths) {
    drawPath(sunTrack({ y: o.date.y, m: 6, d: 21 }), 'rgba(230,120,20,.45)', 2);
    drawPath(sunTrack({ y: o.date.y, m: 12, d: 21 }), 'rgba(70,110,190,.55)', 2);
  }
  const today = sunTrack(o.date);
  drawPath(today, '#f2a516', 4);
  const day = sunDay(o.date);

  ctx.save();
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.font = '600 12px system-ui, sans-serif';
  for (const p of today) { // hour ticks on today's path
    if (p.min % 60 || p.elevation <= 0) continue;
    const [X, Y] = toScreen(...ringPoint(p.azimuth, p.elevation));
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(X, Y, 9, 0, 2 * Math.PI); ctx.fill();
    ctx.fillStyle = '#7a4d00'; ctx.fillText(String(p.min / 60), X, Y);
  }
  const ray = (az: number | null, label: string, col: string) => {
    if (az === null) return;
    const [x0, y0] = toScreen(...CENTER), [x1, y1] = toScreen(...ringPoint(az, 0));
    ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.setLineDash([6, 5]);
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.setLineDash([]);
    const tx = x1 + (x1 - x0) * 0.06, ty = y1 + (y1 - y0) * 0.06;
    ctx.font = '600 13px system-ui, sans-serif';
    const tw = ctx.measureText(label).width + 12;
    ctx.fillStyle = 'rgba(255,255,255,.92)'; ctx.fillRect(tx - tw / 2, ty - 11, tw, 22);
    ctx.fillStyle = col; ctx.fillText(label, tx, ty);
  };
  ray(day.riseAz, `Sunrise ${fmtTime(day.rise)}`, '#d9661a');
  ray(day.setAz, `Sunset ${fmtTime(day.set)}`, '#b8322a');
  if (sun.elevation > 0) { // the sun now
    const [x0, y0] = toScreen(...CENTER), [X, Y] = toScreen(...ringPoint(sun.azimuth, sun.elevation));
    ctx.strokeStyle = 'rgba(242,165,22,.8)'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(X, Y); ctx.stroke();
    ctx.fillStyle = '#f2a516'; ctx.shadowColor = 'rgba(242,165,22,.9)'; ctx.shadowBlur = 18;
    ctx.beginPath(); ctx.arc(X, Y, 13, 0, 2 * Math.PI); ctx.fill(); ctx.shadowBlur = 0;
  }
  // Compass pointing to true north
  const [nx0, ny0] = toScreen(...CENTER), north = sunDirPlan(0);
  const [nx1, ny1] = toScreen(CENTER[0] + north[0], CENTER[1] + north[1]);
  const len = Math.hypot(nx1 - nx0, ny1 - ny0), ux = (nx1 - nx0) / len, uy = (ny1 - ny0) / len;
  const cx = 52, cy = 58;
  ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.beginPath(); ctx.arc(cx, cy, 34, 0, 2 * Math.PI); ctx.fill();
  ctx.fillStyle = '#23201c'; ctx.beginPath();
  ctx.moveTo(cx + ux * 26, cy + uy * 26);
  ctx.lineTo(cx - uy * 8 - ux * 10, cy + ux * 8 - uy * 10);
  ctx.lineTo(cx + uy * 8 - ux * 10, cy - ux * 8 - uy * 10);
  ctx.fill();
  ctx.font = '700 12px system-ui'; ctx.fillText('N', cx - ux * 20, cy - uy * 20);
  ctx.restore();
  return world;
}

// Sun height through the day, with the longest and shortest days for reference
export function drawElevationChart(canvas: HTMLCanvasElement, date: LocalDate, minutes: number) {
  const ctx = canvas.getContext('2d')!;
  const dpr = window.devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
  canvas.width = w * dpr; canvas.height = h * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const L = 28, B = 18;
  const X = (min: number) => L + ((w - L - 6) * min) / 1440, Y = (el: number) => (h - B) * (1 - (el + 10) / 75);
  ctx.clearRect(0, 0, w, h);
  ctx.font = '11px system-ui'; ctx.fillStyle = '#6b645b'; ctx.strokeStyle = '#e3ddd3'; ctx.lineWidth = 1;
  for (const el of [0, 20, 40, 60]) {
    ctx.beginPath(); ctx.moveTo(L, Y(el)); ctx.lineTo(w - 6, Y(el)); ctx.stroke();
    ctx.textAlign = 'right'; ctx.fillText(`${el}°`, L - 4, Y(el) + 4);
  }
  ctx.textAlign = 'center';
  for (const hr of [0, 6, 12, 18, 24]) ctx.fillText(`${hr}h`, X(hr * 60), h - 4);
  const curve = (pts: ReturnType<typeof sunTrack>, col: string, lw: number) => {
    ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.beginPath();
    pts.forEach((p, i) => (i ? ctx.lineTo(X(p.min), Y(p.elevation)) : ctx.moveTo(X(p.min), Y(p.elevation))));
    ctx.stroke();
  };
  curve(sunTrack({ y: date.y, m: 6, d: 21 }), 'rgba(230,120,20,.35)', 1.5);
  curve(sunTrack({ y: date.y, m: 12, d: 21 }), 'rgba(70,110,190,.45)', 1.5);
  curve(sunTrack(date), '#f2a516', 2.5);
  const sun = sunAt(date, minutes);
  ctx.fillStyle = '#23201c'; ctx.beginPath(); ctx.arc(X(minutes), Y(sun.elevation), 4, 0, 2 * Math.PI); ctx.fill();
}
