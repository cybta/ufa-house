// Solar position (NOAA algorithm). Everything is computed locally, no network.
import { SITE } from './site';

export interface SunPosition {
  elevation: number; // degrees above the horizon, with refraction
  geomElev: number; // without refraction
  azimuth: number; // degrees from true north, clockwise
}

export interface SunDay {
  rise: number | null; // minutes after local midnight
  set: number | null;
  noon: number;
  maxElevation: number;
  riseAz: number | null;
  setAz: number | null;
}

export interface LocalDate { y: number; m: number; d: number } // m: 1-12

export const rad = (d: number) => (d * Math.PI) / 180;
export const deg = (r: number) => (r * 180) / Math.PI;
const clamp1 = (v: number) => Math.min(1, Math.max(-1, v));

export function sunPosition(utcMs: number, lat = SITE.lat, lon = SITE.lon): SunPosition {
  const jd = utcMs / 86400000 + 2440587.5;
  const jc = (jd - 2451545) / 36525;
  const L0 = (((280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360) + 360) % 360;
  const M = 357.52911 + jc * (35999.05029 - 0.0001537 * jc);
  const e = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc);
  const C = Math.sin(rad(M)) * (1.914602 - jc * (0.004817 + 0.000014 * jc)) +
    Math.sin(rad(2 * M)) * (0.019993 - 0.000101 * jc) + Math.sin(rad(3 * M)) * 0.000289;
  const omega = 125.04 - 1934.136 * jc;
  const appLong = L0 + C - 0.00569 - 0.00478 * Math.sin(rad(omega));
  const obliq = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60 +
    0.00256 * Math.cos(rad(omega));
  const decl = Math.asin(Math.sin(rad(obliq)) * Math.sin(rad(appLong)));
  const y = Math.tan(rad(obliq / 2)) ** 2;
  const eqTime = 4 * deg(y * Math.sin(2 * rad(L0)) - 2 * e * Math.sin(rad(M)) +
    4 * e * y * Math.sin(rad(M)) * Math.cos(2 * rad(L0)) - 0.5 * y * y * Math.sin(4 * rad(L0)) -
    1.25 * e * e * Math.sin(2 * rad(M)));
  const d = new Date(utcMs);
  const utcMin = d.getUTCHours() * 60 + d.getUTCMinutes() + d.getUTCSeconds() / 60;
  const tst = (((utcMin + eqTime + 4 * lon) % 1440) + 1440) % 1440;
  const ha = tst / 4 - 180;
  const zen = Math.acos(clamp1(Math.sin(rad(lat)) * Math.sin(decl) +
    Math.cos(rad(lat)) * Math.cos(decl) * Math.cos(rad(ha))));
  const geomElev = 90 - deg(zen);
  const a = deg(Math.acos(clamp1((Math.sin(rad(lat)) * Math.cos(zen) - Math.sin(decl)) /
    (Math.cos(rad(lat)) * Math.sin(zen)))));
  const azimuth = ha > 0 ? (a + 180) % 360 : (540 - a) % 360;
  // Atmospheric refraction (NOAA approximation), arc-seconds
  let refr = 0;
  if (geomElev > 85) refr = 0;
  else if (geomElev > 5) {
    const t = Math.tan(rad(geomElev));
    refr = 58.1 / t - 0.07 / t ** 3 + 0.000086 / t ** 5;
  } else if (geomElev > -0.575) {
    refr = 1735 + geomElev * (-518.2 + geomElev * (103.4 + geomElev * (-12.79 + geomElev * 0.711)));
  } else refr = -20.772 / Math.tan(rad(geomElev));
  return { elevation: geomElev + refr / 3600, geomElev, azimuth };
}

// Local date and minutes after local midnight -> UTC milliseconds
export const localToUtc = ({ y, m, d }: LocalDate, min: number) =>
  Date.UTC(y, m - 1, d) + (min - SITE.utcOffsetMin) * 60000;

export const sunAt = (date: LocalDate, min: number) => sunPosition(localToUtc(date, min));

export function sunDay(date: LocalDate): SunDay {
  const h = -0.833; // upper limb on the horizon, with refraction
  let rise: number | null = null, set: number | null = null, noon = 0, maxEl = -90;
  let prev = sunAt(date, 0).geomElev;
  for (let min = 1; min <= 1440; min++) {
    const el = sunAt(date, min).geomElev;
    if (prev < h && el >= h && rise === null) rise = min - 1 + (h - prev) / (el - prev);
    if (prev >= h && el < h) set = min - 1 + (prev - h) / (prev - el);
    if (el > maxEl) { maxEl = el; noon = min; }
    prev = el;
  }
  return {
    rise, set, noon,
    maxElevation: sunAt(date, noon).elevation,
    riseAz: rise !== null ? sunAt(date, rise).azimuth : null,
    setAz: set !== null ? sunAt(date, set).azimuth : null,
  };
}

// The sun's track through one day, every `step` minutes
export function sunTrack(date: LocalDate, step = 5) {
  const pts: (SunPosition & { min: number })[] = [];
  for (let min = 0; min <= 1440; min += step) pts.push({ min, ...sunAt(date, min) });
  return pts;
}

export const siteNow = (): LocalDate & { min: number } => {
  const t = new Date(Date.now() + SITE.utcOffsetMin * 60000);
  return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate(),
    min: t.getUTCHours() * 60 + t.getUTCMinutes() };
};

export const fmtTime = (min: number | null) => {
  if (min === null) return '--:--';
  const t = Math.round(min);
  return `${String(Math.floor(t / 60) % 24).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;
};

const COMPASS = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'];
export const compass = (az: number) => COMPASS[Math.round(az / 22.5) % 16];

const SIDES = ['top', 'top-right', 'right', 'bottom-right', 'bottom', 'bottom-left', 'left', 'top-left'];
// Which side of the plan a true bearing falls on
export const planSide = (az: number) =>
  SIDES[Math.round(((((az - SITE.planNorthBearing) % 360) + 360) % 360) / 45) % 8];

// Unit vector towards the sun on the ground, in plan/scene coordinates (x right, z down the plan)
export function sunDirPlan(azimuth: number): [number, number] {
  const r = rad(azimuth - SITE.planNorthBearing);
  return [Math.sin(r), -Math.cos(r)];
}

// Unit vector towards the sun in the 3D scene (y up)
export function sunDirScene({ azimuth, elevation }: SunPosition): [number, number, number] {
  const [x, z] = sunDirPlan(azimuth), c = Math.cos(rad(elevation));
  return [x * c, Math.sin(rad(elevation)), z * c];
}

export const dateKey = ({ y, m, d }: LocalDate) =>
  `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
