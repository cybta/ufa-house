import * as THREE from 'three';

// Realistic surfaces swapped onto GLB materials by name when a model loads
// (see ThreeModel.surfaces). Materials are built once and shared.
export type SurfaceId = 'gardenGround' | 'kitchenBeige';

const loader = new THREE.TextureLoader();

const loadTiled = (url: string, repeat: [number, number], srgb: boolean) => {
  const tex = loader.load(url);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(...repeat);
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.anisotropy = 8;
  return tex;
};

// Garden plane in land.glb: 32.4 x 39 m with 0..1 UVs.
// One repeat of the mud & leaves scan covers about 2 m.
const GARDEN_SIZE: [number, number] = [32.4, 39];
const GROUND_TILE_M = 2;

const factories: Record<SurfaceId, () => THREE.Material> = {
  // Warm the sand finish to compensate for the cool daylight and AgX desaturation.
  kitchenBeige: () => new THREE.MeshStandardMaterial({
    name: 'Sand beige lacquer',
    color: '#ffe0b9',
    roughness: 0.53,
    side: THREE.DoubleSide,
  }),
  gardenGround: () => {
    const repeat: [number, number] = [
      GARDEN_SIZE[0] / GROUND_TILE_M,
      GARDEN_SIZE[1] / GROUND_TILE_M,
    ];
    return new THREE.MeshStandardMaterial({
      name: 'garden-mud-leaves',
      map: loadTiled('/textures/ground/mud-leaves-color.jpg', repeat, true),
      normalMap: loadTiled('/textures/ground/mud-leaves-normal.jpg', repeat, false),
      roughnessMap: loadTiled('/textures/ground/mud-leaves-rough.jpg', repeat, false),
      roughness: 1,
      metalness: 0,
    });
  },
};

const cache = new Map<SurfaceId, THREE.Material>();

export const getSurface = (id: SurfaceId) => {
  let mat = cache.get(id);
  if (!mat) {
    mat = factories[id]();
    cache.set(id, mat);
  }
  return mat;
};

// Replace materials by their GLB name, e.g. { Material: 'gardenGround' }
export const applySurfaces = (
  scene: THREE.Object3D,
  surfaces: Record<string, SurfaceId>
) => {
  scene.traverse((child) => {
    const mesh = child as THREE.Mesh;
    if (!mesh.isMesh || Array.isArray(mesh.material)) return;
    const id = surfaces[mesh.material.name];
    if (id) mesh.material = getSurface(id);
  });
};
