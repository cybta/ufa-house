export type TimeOfDay = 'day' | 'night';

export interface LightingPreset {
  // Day renders the Sky shader (also used as the reflection/IBL source),
  // night a flat background with stars and a night HDRI for reflections
  sky: boolean;
  background: string;
  environmentIntensity: number;
  // Sky/ground bounce light, replaces the flat ambient light
  hemisphere: { sky: string; ground: string; intensity: number };
  sun: {
    // Direction to the sun/moon, relative to the house (also drives the Sky shader)
    direction: [number, number, number];
    intensity: number;
    color: string;
  };
  ao: { intensity: number; color: string };
}

export const lightingPresets: Record<TimeOfDay, LightingPreset> = {
  day: {
    sky: true,
    background: '#87ceeb',
    environmentIntensity: 0.55,
    hemisphere: { sky: '#cfe3ff', ground: '#8c7b62', intensity: 0.45 },
    // Mid-afternoon sun, warm white
    sun: { direction: [12, 16, 9], intensity: 3.2, color: '#fff2de' },
    ao: { intensity: 2.5, color: '#000000' },
  },
  night: {
    sky: false,
    background: '#0b1026',
    environmentIntensity: 0.25,
    hemisphere: { sky: '#26355e', ground: '#0d0d12', intensity: 0.08 },
    // Moonlight: dim and cool, coming from the opposite side
    sun: { direction: [-10, 15, -10], intensity: 0.35, color: '#9db4ff' },
    ao: { intensity: 2, color: '#000000' },
  },
};
