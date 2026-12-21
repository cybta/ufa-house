import { useTexture } from '@react-three/drei';
import { useEffect, useMemo } from 'react';
import * as THREE from 'three';

const pitch = .6;
const joint = .003;

// Clip the same tile grid into both door reveals, ending under each closed leaf.
// Keep the original continuous floor collider below the 2 mm finish.
const footprint = [
  [-5.93, -5.83, 4.4, 5.3],
  [-5.83, -4.15, 4.1, 5.9],
  [-4.15, -3.934, 4.4, 5.3],
];

function surface(grout: boolean) {
  const positions: number[] = [];
  const uvs: number[] = [];
  const inset = grout ? 0 : joint / 2;
  for (let col = 0; col < 4; col++) {
    for (let row = 0; row < 3; row++) {
      const x = -6.13 + col * pitch;
      const z = 4.1 + row * pitch;
      for (const [left, right, back, front] of footprint) {
        const a = Math.max(left, x + inset), b = Math.min(right, x + pitch - inset);
        const c = Math.max(back, z + inset), d = Math.min(front, z + pitch - inset);
        if (a >= b || c >= d) continue;
        for (const [px, pz] of [[a, c], [a, d], [b, d], [a, c], [b, d], [b, c]]) {
          positions.push(px, grout ? .601 : .602, pz);
          // Quarter-turn adjacent stones without stretching cut tiles at the walls.
          let u = (px - x) / pitch, v = 1 - (pz - z) / pitch;
          for (let i = 0; i < (col + 3 * row) % 4; i++) [u, v] = [v, 1 - u];
          uvs.push(u, v);
        }
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geometry.computeVertexNormals();
  return geometry;
}

export function EntranceFloor() {
  const texture = useTexture('/textures/floors/entrance-tiles.png');
  const stone = useMemo(() => {
    const map = texture.clone();
    map.colorSpace = THREE.SRGBColorSpace;
    map.anisotropy = 8;
    return map;
  }, [texture]);
  useEffect(() => () => stone.dispose(), [stone]);
  const tiles = useMemo(() => surface(false), []);
  const grout = useMemo(() => surface(true), []);
  return (
    <group name="Entrance floor">
      <mesh geometry={grout} receiveShadow>
        <meshStandardMaterial color="#626361" roughness={.95} />
      </mesh>
      <mesh geometry={tiles} receiveShadow>
        <meshStandardMaterial map={stone} roughness={.58} bumpMap={stone} bumpScale={.0004} />
      </mesh>
    </group>
  );
}
