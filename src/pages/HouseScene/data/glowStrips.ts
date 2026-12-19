import type { GlowStripRotation } from '../components/GlowStrip';

export interface GlowStripData {
  name: string;
  position: [number, number, number];
  length?: number;
  rotation?: GlowStripRotation;
}

export const glowStrips: GlowStripData[] = [
  // {
  //   name: 'bigBed Underbed bottom',
  //   position: [-8.74, 3.7, 1.85],
  //   length: 1.6,
  //   rotation: 90,
  // },
  // {
  //   name: 'bigBed Underbed left',
  //   position: [-9.65, 3.68, 2.6],
  //   length: 1.8,
  //   rotation: 0,
  // },
];
