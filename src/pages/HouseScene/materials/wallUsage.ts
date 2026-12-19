import { useSyncExternalStore } from 'react';
import * as THREE from 'three';
import { allWalls, subscribeWalls, wallsVersion } from './wallFinishes';

// Inside faces of the house's outer walls (three.js x and z, metres). A wall
// lying outside this box is part of the facade. Matches tools/rooms/areas.py.
const INSIDE_X: [number, number] = [-10.86, -4.14];
const INSIDE_Z: [number, number] = [0.14, 8.86];

export interface WallInfo {
  area: number; // m2, net (openings are holes in the model)
  facade: boolean;
}

const a = new THREE.Vector3();
const b = new THREE.Vector3();
const c = new THREE.Vector3();

const measureWall = (mesh: THREE.Mesh): WallInfo => {
  mesh.updateWorldMatrix(true, false);
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const index = geo.index;
  const count = index ? index.count : pos.count;
  let area = 0;
  for (let i = 0; i < count; i += 3) {
    const [ia, ib, ic] = index
      ? [index.getX(i), index.getX(i + 1), index.getX(i + 2)]
      : [i, i + 1, i + 2];
    a.fromBufferAttribute(pos, ia).applyMatrix4(mesh.matrixWorld);
    b.fromBufferAttribute(pos, ib).applyMatrix4(mesh.matrixWorld);
    c.fromBufferAttribute(pos, ic).applyMatrix4(mesh.matrixWorld);
    area += b.sub(a).cross(c.sub(a)).length() / 2;
  }

  // A wall is flat: its thin side of the bounding box tells which way it faces
  const box = new THREE.Box3().setFromObject(mesh);
  const size = box.getSize(new THREE.Vector3());
  const centre = box.getCenter(new THREE.Vector3());
  const facade =
    size.x < size.z
      ? centre.x < INSIDE_X[0] || centre.x > INSIDE_X[1]
      : centre.z < INSIDE_Z[0] || centre.z > INSIDE_Z[1];
  return { area, facade };
};

const info = new Map<string, WallInfo>();
export const wallInfo = (wall: string, mesh: THREE.Mesh) => {
  let w = info.get(wall);
  if (!w) {
    w = measureWall(mesh);
    info.set(wall, w);
  }
  return w;
};

export interface FinishUsage {
  inside: number;
  facade: number;
}

// m2 of walls per finish id, from the current choices
export const finishUsage = () => {
  const usage = new Map<string, FinishUsage>();
  allWalls().forEach(([wall, mesh]) => {
    const { area, facade } = wallInfo(wall, mesh);
    const id = (mesh.userData.finishId as string | undefined) ?? 'original';
    const u = usage.get(id) ?? { inside: 0, facade: 0 };
    if (facade) u.facade += area;
    else u.inside += area;
    usage.set(id, u);
  });
  return usage;
};

export const wallArea = (wall: string) => {
  const mesh = allWalls().find(([name]) => name === wall)?.[1];
  return mesh ? wallInfo(wall, mesh).area : 0;
};

// Re-renders the caller whenever a wall changes finish
export const useWallsVersion = () => useSyncExternalStore(subscribeWalls, wallsVersion);
