import * as THREE from 'three';
import { sunDirScene, type SunPosition } from '../../../lib/sun/solar';
import { lightingPresets, type LightingPreset } from './lightingPresets';

// Lighting for a real sun position (the "sun" tool): direction from the date and
// time, warm and dim near the horizon, the night preset once the sun is well down.
const SUN_DISTANCE = 40;
const smooth = (a: number, b: number, v: number) => {
  const t = Math.min(1, Math.max(0, (v - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const mix = (a: string, b: string, t: number) => `#${new THREE.Color(a).lerp(new THREE.Color(b), t).getHexString()}`;

export function sunLighting(sun: SunPosition): LightingPreset {
  const day = lightingPresets.day, night = lightingPresets.night;
  if (sun.elevation < -6) return night;
  const [x, y, z] = sunDirScene(sun);
  const light = smooth(-1, 12, sun.elevation); // direct sun strength
  const sky = smooth(-6, 8, sun.elevation); // twilight -> daylight
  const warm = 1 - smooth(2, 30, sun.elevation); // golden hour
  return {
    sky: true,
    background: day.background,
    environmentIntensity: night.environmentIntensity + (day.environmentIntensity - night.environmentIntensity) * sky,
    hemisphere: {
      sky: mix(night.hemisphere.sky, day.hemisphere.sky, sky),
      ground: mix(night.hemisphere.ground, day.hemisphere.ground, sky),
      intensity: night.hemisphere.intensity + (day.hemisphere.intensity - night.hemisphere.intensity) * sky,
    },
    sun: {
      direction: [x * SUN_DISTANCE, y * SUN_DISTANCE, z * SUN_DISTANCE],
      intensity: day.sun.intensity * light,
      color: mix(day.sun.color, '#ff9e57', warm),
    },
    ao: day.ao,
  };
}
