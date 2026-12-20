import { useGLTF } from '@react-three/drei';
import { useMemo } from 'react';
import { LatheGeometry, Object3D, Vector2 } from 'three';

const warm = '#ffe4ba';
const graphite = { color: '#302e2c', metalness: 0.46, roughness: 0.38 };

// A short, smooth lip below the opal disc. Keep the walnut grain at board scale.
function walnutRim() {
  const profile = [
    [236, -57], [236, -68], [237, -70], [248, -70], [249.5, -69.5],
    [250, -68], [250, -5], [249, -3], [247, -2], [236, -2],
  ].map(([r, y]) => new Vector2(r / 1000, y / 1000));
  const rim = new LatheGeometry(profile, 128);
  const uv = rim.attributes.uv;
  for (let i = 0; i < uv.count; i++) {
    uv.setXY(i, uv.getX(i), 0.45 + rim.attributes.position.getY(i) / 0.8);
  }
  return rim;
}

// Both the light and its target follow the barrel's local downward axis.
function Beam({ on, wide = false }: { on: boolean; wide?: boolean }) {
  const target = useMemo(() => new Object3D(), []);
  return (
    <>
      <primitive object={target} position-y={-1} />
      {/* Three.js defaults to (0, 1, 0). The parent already sits at the lens. */}
      <spotLight position={[0, 0, 0]} target={target} color={warm} intensity={on ? (wide ? 16 : 3.8) : 0}
        distance={wide ? 3.8 : 2.3} angle={wide ? 1.16 : 0.55} penumbra={0.82} />
    </>
  );
}

function FlushMount({ x, on }: { x: number; on: boolean }) {
  const { materials } = useGLTF('/3dmodels/living/dining-set.glb');
  const rim = useMemo(() => walnutRim(), []);
  return (
    <group position={[x, 0, 1.85]}>
      <mesh position-y={-0.003}>
        <cylinderGeometry args={[0.242, 0.242, 0.006, 96]} />
        <meshStandardMaterial {...graphite} />
      </mesh>
      <mesh geometry={rim} material={materials['Satin walnut']} />
      <mesh position-y={-0.057}>
        <cylinderGeometry args={[0.237, 0.237, 0.009, 128]} />
        <meshStandardMaterial color="#fffaf0" emissive={warm} emissiveIntensity={on ? 3.25 : 0} />
      </mesh>
      <group position-y={-0.072}><Beam on={on} wide /></group>
    </group>
  );
}

function TrackHead({ z, tilt, on }: { z: number; tilt: number; on: boolean }) {
  return (
    <group position={[0, -0.024, z]}>
      <mesh>
        <boxGeometry args={[0.036, 0.018, 0.085]} />
        <meshStandardMaterial {...graphite} />
      </mesh>
      <mesh position-y={-0.034}>
        <cylinderGeometry args={[0.008, 0.008, 0.056, 24]} />
        <meshStandardMaterial {...graphite} />
      </mesh>
      <group position-y={-0.062} rotation-z={tilt}>
        <mesh rotation-x={Math.PI / 2}>
          <cylinderGeometry args={[0.012, 0.012, 0.077, 32]} />
          <meshStandardMaterial color="#a68b69" metalness={0.68} />
        </mesh>
        <mesh position-y={-0.044}>
          <cylinderGeometry args={[0.035, 0.035, 0.116, 48]} />
          <meshStandardMaterial {...graphite} />
        </mesh>
        <mesh position-y={-0.103}>
          <cylinderGeometry args={[0.031, 0.031, 0.003, 48]} />
          <meshStandardMaterial color="#100f0e" />
        </mesh>
        <mesh position-y={-0.105} rotation-x={Math.PI / 2}>
          <circleGeometry args={[0.024, 48]} />
          <meshStandardMaterial emissive={warm} emissiveIntensity={on ? 6 : 0} />
        </mesh>
        <group position-y={-0.108}><Beam on={on} /></group>
      </group>
    </group>
  );
}

export function OpenSpaceLights({ on }: { on: boolean }) {
  return (
    <group position-y={3.4}>
      <FlushMount x={-9.15} on={on} />
      <FlushMount x={-6.75} on={on} />
      {/* Positive Z rotation tilts the heads towards the east cabinet run (+X). */}
      <group position={[-5.18, 0, 1.87]}>
        <mesh position-y={-0.01}>
          <boxGeometry args={[0.034, 0.02, 1.8]} />
          <meshStandardMaterial {...graphite} />
        </mesh>
        <TrackHead z={-0.73} tilt={0.38} on={on} />
        <TrackHead z={0} tilt={0.68} on={on} />
        <TrackHead z={0.73} tilt={0.68} on={on} />
      </group>
    </group>
  );
}
