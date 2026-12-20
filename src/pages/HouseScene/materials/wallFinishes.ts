import * as THREE from 'three';
import {
  ORIGINAL_FINISH,
  wallFinishes,
  type WallFinish,
} from '../data/wallMaterials';
import { DEFAULT_WALL_FINISHES } from '../data/wallDefaults';

// Walls in house-finished.glb carry their own material named "wall-..."
// (tools/rooms/house_walls.py). This module finds them, swaps their
// material and remembers the choice in the browser.
const WALL_PREFIX = 'wall-';
// The north and south plaster runs continue into the open dining area.
const livingPlaster = new Set([
  'wall-f1-x+1085--17', 'wall-f1-y-15--67', 'wall-f1-y+375--91',
  'wall-f1-x-835-0', 'wall-f1-x+975-0',
]);
const STORAGE_KEY = 'ufahouse.wallFinishes';

const walls = new Map<string, THREE.Mesh>();

// Lets the UI (wall usage panel) follow changes: bumped on every change
const listeners = new Set<() => void>();
let version = 0;
const changed = () => {
  version += 1;
  listeners.forEach((l) => l());
};
export const subscribeWalls = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};
export const wallsVersion = () => version;
const materials = new Map<string, THREE.Material>();
const loader = new THREE.TextureLoader();
const WALLPAPER_SCALE = 0.75;
const wallpaperDaylight = new THREE.Uniform(true);

export const setWallpaperDaylight = (day: boolean) => {
  wallpaperDaylight.value = day;
};

// Saved choices, or the defaults when this browser has never changed a wall
const loadChoices = (): Record<string, string> => {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved === null) return { ...DEFAULT_WALL_FINISHES };
  try {
    return JSON.parse(saved);
  } catch {
    return { ...DEFAULT_WALL_FINISHES };
  }
};

const saveChoice = (wall: string, finishId: string) => {
  const choices = loadChoices();
  if (finishId === ORIGINAL_FINISH) delete choices[wall];
  else choices[wall] = finishId;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(choices));
};

// The second UV map is in metres. Scale each tile, including its normal map.
// glTF UVs expect unflipped images (flipY false), or they'd be upside down.
const texture = (url: string, sizeM: [number, number], srgb: boolean) => {
  const tex = loader.load(url);
  tex.flipY = false;
  tex.channel = 1;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1 / (sizeM[0] * WALLPAPER_SCALE), 1 / (sizeM[1] * WALLPAPER_SCALE));
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.anisotropy = 8;
  return tex;
};

const buildMaterial = (finish: WallFinish) => {
  const size = finish.sizeM ?? [1, 1];
  const material = new THREE.MeshStandardMaterial({
    name: `finish-${finish.id}`,
    color: finish.color ?? '#ffffff',
    roughness: finish.roughness ?? 0.9,
    metalness: 0,
    map: finish.map ? texture(finish.map, size, true) : null,
    normalMap: finish.normalMap ? texture(finish.normalMap, size, false) : null,
    roughnessMap: finish.roughnessMap
      ? texture(finish.roughnessMap, size, false)
      : null,
  });
  if (finish.map) {
    // Approximate the inverse of AgX for the pale wallpaper swatches.
    // Keep a contribution from the lit surface for shadows and woven detail.
    material.onBeforeCompile = (shader) => {
      shader.uniforms.wallpaperDaylight = wallpaperDaylight;
      shader.fragmentShader = 'uniform bool wallpaperDaylight;\n' + shader.fragmentShader.replace(
        '#include <opaque_fragment>',
        `if (wallpaperDaylight) {
          vec3 paper = 3.3 * pow(diffuseColor.rgb, vec3(2.8));
          outgoingLight = paper + 0.6 * outgoingLight;
        }
        #include <opaque_fragment>`,
      );
    };
  }
  return material;
};

const materialFor = (finishId: string) => {
  const finish = wallFinishes.find((f) => f.id === finishId);
  if (!finish) return null;
  let mat = materials.get(finishId);
  if (!mat) {
    mat = buildMaterial(finish);
    materials.set(finishId, mat);
  }
  return mat;
};

const setFinish = (mesh: THREE.Mesh, finishId: string) => {
  const original = mesh.userData.originalMaterial as THREE.Material;
  mesh.material =
    finishId === ORIGINAL_FINISH ? original : (materialFor(finishId) ?? original);
  mesh.userData.finishId = finishId;
};

// Finds the walls once the house has loaded and re-applies saved choices.
// Returns how many walls are known.
export const registerWalls = (scene: THREE.Object3D) => {
  const choices = loadChoices();
  scene.traverse((child) => {
    const mesh = child as THREE.Mesh;
    if (!mesh.isMesh || mesh.userData.wallName) return;
    const mat = mesh.material as THREE.Material;
    if (Array.isArray(mesh.material) || !mat.name.startsWith(WALL_PREFIX)) return;
    mesh.userData.wallName = mat.name;
    if (livingPlaster.has(mat.name) && mat instanceof THREE.MeshStandardMaterial) {
      const plaster = mat.clone();
      plaster.color.set('#ffe2c3');
      mesh.userData.originalMaterial = plaster;
    } else {
      mesh.userData.originalMaterial = mat;
    }
    walls.set(mat.name, mesh);
    setFinish(mesh, choices[mat.name] ?? ORIGINAL_FINISH);
  });
  if (walls.size) changed();
  return walls.size;
};

// Every wall mesh, for measuring areas (see wallUsage.ts)
export const allWalls = () => [...walls.entries()];

export const wallNameOf = (object: THREE.Object3D): string | null =>
  (object.userData.wallName as string | undefined) ?? null;

export const finishOf = (wall: string) =>
  (walls.get(wall)?.userData.finishId as string | undefined) ?? ORIGINAL_FINISH;

export const applyFinish = (wall: string, finishId: string) => {
  const mesh = walls.get(wall);
  if (!mesh) return;
  setFinish(mesh, finishId);
  saveChoice(wall, finishId);
  if (highlighted) highlightFinish(highlighted);
  else changed();
};

// Back to DEFAULT_WALL_FINISHES on every wall
export const resetToDefaults = () => {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(DEFAULT_WALL_FINISHES));
  walls.forEach((mesh, wall) => setFinish(mesh, DEFAULT_WALL_FINISHES[wall] ?? ORIGINAL_FINISH));
  if (highlighted) highlightFinish(highlighted);
  else changed();
};

// Shows every wall with one finish in a bright tint, through other walls, so
// it can be found from anywhere in the house. null clears it.
const highlightMaterial = new THREE.MeshBasicMaterial({
  color: '#ff3df5', transparent: true, opacity: 0.6, depthTest: false, depthWrite: false,
});
const overlays: THREE.Mesh[] = [];
let highlighted: string | null = null;
export const highlightedFinish = () => highlighted;
export const highlightFinish = (finishId: string | null) => {
  overlays.splice(0).forEach((o) => o.removeFromParent());
  highlighted = finishId;
  if (finishId) {
    walls.forEach((mesh) => {
      if ((mesh.userData.finishId ?? ORIGINAL_FINISH) !== finishId) return;
      const overlay = new THREE.Mesh(mesh.geometry, highlightMaterial);
      overlay.renderOrder = 999;
      overlay.raycast = () => {}; // never in the way of aiming or measuring
      mesh.add(overlay);
      overlays.push(overlay);
    });
  }
  changed();
};
