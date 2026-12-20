import { useLayoutEffect, useMemo } from 'react';
import { setWallpaperDaylight } from '../materials/wallFinishes';
import { Environment, Sky, Stars } from '@react-three/drei';
import * as THREE from 'three';
import type { LightingPreset } from '../data/lightingPresets';

// Center of the house: the sun's shadow camera is aimed here so the
// whole building sits inside a tight, high-resolution shadow frustum
const HOUSE_CENTER: [number, number, number] = [-7.5, 0, 4.5];
const SHADOW_EXTENT = 16;

export const SceneLighting = ({ lighting }: { lighting: LightingPreset }) => {
  useLayoutEffect(() => {
    setWallpaperDaylight(lighting.sky);
  }, [lighting.sky]);

  const target = useMemo(() => {
    const obj = new THREE.Object3D();
    obj.position.set(...HOUSE_CENTER);
    return obj;
  }, []);

  const [dx, dy, dz] = lighting.sun.direction;
  const sunPosition: [number, number, number] = [
    HOUSE_CENTER[0] + dx,
    HOUSE_CENTER[1] + dy,
    HOUSE_CENTER[2] + dz,
  ];

  return (
    <>
      <color attach="background" args={[lighting.background]} />

      {lighting.sky ? (
        <>
          {/* Visible sky, with the sun disc where the shadows come from */}
          <Sky sunPosition={lighting.sun.direction} turbidity={6} rayleigh={1.5} />
          {/* Same sky baked into the environment map, so reflections and
              image-based light match what you see outside */}
          <Environment
            key="day-env"
            resolution={256}
            frames={1}
            environmentIntensity={lighting.environmentIntensity}
          >
            <Sky sunPosition={lighting.sun.direction} turbidity={6} rayleigh={1.5} />
          </Environment>
        </>
      ) : (
        <>
          <Stars radius={100} depth={50} count={4000} factor={4} fade />
          <Environment
            key="night-env"
            preset="night"
            environmentIntensity={lighting.environmentIntensity}
          />
        </>
      )}

      <hemisphereLight
        args={[
          lighting.hemisphere.sky,
          lighting.hemisphere.ground,
          lighting.hemisphere.intensity,
        ]}
      />

      <primitive object={target} />
      <directionalLight
        position={sunPosition}
        target={target}
        intensity={lighting.sun.intensity}
        color={lighting.sun.color}
        castShadow
        shadow-mapSize={[4096, 4096]}
        shadow-bias={-0.0002}
        shadow-normalBias={0.03}
        shadow-radius={4}
        shadow-camera-near={1}
        shadow-camera-far={80}
        shadow-camera-left={-SHADOW_EXTENT}
        shadow-camera-right={SHADOW_EXTENT}
        shadow-camera-top={SHADOW_EXTENT}
        shadow-camera-bottom={-SHADOW_EXTENT}
      />
    </>
  );
};
