import * as THREE from 'three';

// A mesh the player can actually see: visible all the way up, and with a
// visible material (skips the invisible physics/collision helpers)
export const isRenderedMesh = (object: THREE.Object3D) => {
  if (!(object as THREE.Mesh).isMesh) return false;
  const material = (object as THREE.Mesh).material as THREE.Material;
  if (!material || material.visible === false) return false;
  let current: THREE.Object3D | null = object;
  while (current) {
    if (!current.visible) return false;
    current = current.parent;
  }
  return true;
};
