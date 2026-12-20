import type { SurfaceId } from './pages/HouseScene/materials/surfaces';

export interface ThreeModel {
  name: string;
  model: string;
  position: [number, number, number];
  rotation?: [number, number, number];
  // Swap GLB materials (by name) for realistic surfaces, e.g. { Material: 'gardenGround' }
  surfaces?: Record<string, SurfaceId>;
  collisionBoxes?: { position: [number, number, number]; args: [number, number, number] }[];
  // Move named nodes of the GLB by [x, y, z] meters (applied before physics)
  nodeOffsets?: Record<string, [number, number, number]>;
}
