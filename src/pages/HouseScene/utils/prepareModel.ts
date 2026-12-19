import * as THREE from 'three';

// Prepares a loaded GLTF scene for realistic rendering:
// - every mesh receives shadows; opaque meshes also cast them
//   (glass must not cast, or sunlight never enters the house)
// - textures get max anisotropic filtering so floors stay sharp at grazing angles
export const prepareModel = (scene: THREE.Object3D, maxAnisotropy: number) => {
  scene.traverse((child) => {
    const mesh = child as THREE.Mesh;
    if (!mesh.isMesh) return;

    const materials = Array.isArray(mesh.material)
      ? mesh.material
      : [mesh.material];

    const seeThrough = materials.some((m) => {
      const mat = m as THREE.MeshPhysicalMaterial;
      return mat.transparent || mat.opacity < 1 || (mat.transmission ?? 0) > 0;
    });

    mesh.castShadow = !seeThrough;
    mesh.receiveShadow = true;

    materials.forEach((m) => {
      const mat = m as THREE.MeshStandardMaterial;
      [mat.map, mat.normalMap, mat.roughnessMap, mat.metalnessMap, mat.aoMap].forEach(
        (tex) => {
          if (tex && tex.anisotropy !== maxAnisotropy) {
            tex.anisotropy = maxAnisotropy;
            tex.needsUpdate = true;
          }
        }
      );
    });
  });
};
