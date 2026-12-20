import { useLayoutEffect, useMemo } from 'react';
import { useThree } from '@react-three/fiber';
import { setWallpaperDaylight } from '../materials/wallFinishes';
import { Environment, Sky, Stars } from '@react-three/drei';
import * as THREE from 'three';
import type { LightingPreset } from '../data/lightingPresets';

// Center of the house: the sun's shadow camera is aimed here so the
// whole building sits inside a tight, high-resolution shadow frustum
const HOUSE_CENTER: [number, number, number] = [-7.5, 0, 4.5];
const SHADOW_EXTENT = 16;
// With the real sun ("sun" tool) the shadow frame covers the whole plot, for the garden
const PLOT_CENTER: [number, number, number] = [-11, 0, 1];
const PLOT_EXTENT = 20;

interface LightingProps {
  lighting: LightingPreset;
  wholePlot: boolean;
  shadowLayout: string | null;
}

export const SceneLighting = ({ lighting, wholePlot, shadowLayout }: LightingProps) => {
  const center = wholePlot ? PLOT_CENTER : HOUSE_CENTER;
  const extent = wholePlot ? PLOT_EXTENT : SHADOW_EXTENT;
  useLayoutEffect(() => {
    setWallpaperDaylight(lighting.sky);
  }, [lighting.sky]);

  const target = useMemo(() => {
    const obj = new THREE.Object3D();
    obj.position.set(...center);
    return obj;
  }, [center]);

  const [dx, dy, dz] = lighting.sun.direction;
  const get = useThree(state => state.get);
  // The sun's shadow camera is fixed in world space. Walking and looking
  // around can reuse its map until the sun or the shadow casters change.
  useLayoutEffect(() => {
    const { gl, invalidate } = get();
    const shadows = gl.shadowMap;
    const previous = shadows.autoUpdate;
    shadows.autoUpdate = shadowLayout === null;
    shadows.needsUpdate = true;
    invalidate();
    return () => { shadows.autoUpdate = previous; };
  }, [get, shadowLayout, wholePlot, dx, dy, dz]);
  const sunPosition: [number, number, number] = [center[0] + dx, center[1] + dy, center[2] + dz];
  // The environment map is baked once per mount: re-bake it when the sun moves a few degrees
  const length = Math.hypot(dx, dy, dz) || 1;
  const envKey = [dx, dy, dz].map(v => Math.round((v / length) * 20)).join(',');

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
            key={`day-env-${envKey}`}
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
        shadow-camera-far={100}
        shadow-camera-left={-extent}
        shadow-camera-right={extent}
        shadow-camera-top={extent}
        shadow-camera-bottom={-extent}
      />
    </>
  );
};
