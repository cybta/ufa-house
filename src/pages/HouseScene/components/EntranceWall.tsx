import { useGLTF } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import { useLayoutEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';

export type EntranceFinish = 'mirror' | 'print';

function arch(inset: number) {
  const shape = new THREE.Shape();
  const r = 0.29 - inset;
  shape.moveTo(-r, inset);
  shape.lineTo(r, inset);
  shape.lineTo(r, 0.74);
  shape.absarc(0, 0.74, r, 0, Math.PI, false);
  shape.closePath();
  return shape;
}

const frame = arch(0);
const glass = arch(0.015);
const edge = { depth: 0.028, bevelThickness: 0.0015, bevelSize: 0.0015, bevelSegments: 3 };

function EntranceMirror() {
  const reflection = useRef<Reflector>(null);
  const { materials } = useGLTF('/3dmodels/entry-shoes.glb');
  const mirror = useMemo(() => new Reflector(new THREE.ShapeGeometry(glass, 48), {
    textureWidth: 1024, textureHeight: 1024, multisample: 2,
    color: new THREE.Color(0.47, 0.47, 0.46), clipBias: 0.0003,
  }), []);
  useLayoutEffect(() => () => {
    mirror.geometry.dispose();
    mirror.dispose();
  }, [mirror]);

  useFrame(({ camera }) => {
    if (!reflection.current) return;
    const { x, y, z } = camera.position;
    reflection.current.visible = y < 3.4 && z > 4.1 && z < 5.91 && x > -8.7 && x < -2;
  });

  return (
    <group position={[-5.43, 1.41, 4.103]}>
      <mesh material={materials['Satin walnut']} castShadow receiveShadow>
        <extrudeGeometry args={[frame, edge]} />
      </mesh>
      <primitive ref={reflection} object={mirror} position-z={0.0305} />
    </group>
  );
}

function EntrancePrint() {
  const { scene } = useGLTF('/3dmodels/entry-print.glb');
  return <primitive object={scene} position={[-4.99, 0.6, 4.1]} />;
}

export function EntranceWall({ finish }: { finish: EntranceFinish }) {
  return finish === 'mirror' ? <EntranceMirror /> : <EntrancePrint />;
}
