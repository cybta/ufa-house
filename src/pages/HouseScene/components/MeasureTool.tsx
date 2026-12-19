import { useEffect, useMemo, useRef, useState } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { Line } from '@react-three/drei';
import * as THREE from 'three';
import { isRenderedMesh } from '../utils/raycast';
import { measure, type Measurement, type SurfacePick } from '../utils/measure';

export interface MeasureReading {
  // first: pick the first surface. second: aiming at the second (result is
  // live). done: both picked.
  step: 'first' | 'second' | 'done';
  result: Measurement | null;
}

interface MeasureToolProps {
  onReading: (reading: MeasureReading) => void;
}

// Ignore hits further than this (also skips the huge Sky box)
const MAX_DISTANCE = 50;
const AIM_INTERVAL_S = 1 / 20;
const SCREEN_CENTER = new THREE.Vector2(0, 0);
const raycaster = new THREE.Raycaster(undefined, undefined, 0, MAX_DISTANCE);

// Pick two surfaces at the crosshair (click, click) and get the distance
// between them: wall to wall when they're parallel. After the first pick the
// line and distance follow the crosshair. Click again to start over;
// Backspace or right-click clears. Works while the pointer is locked.
// Mount it only while measuring; unmounting clears the measurement.
export const MeasureTool = ({ onReading }: MeasureToolProps) => {
  const { camera, scene } = useThree();
  const [picks, setPicks] = useState<SurfacePick[]>([]);
  const [aim, setAim] = useState<SurfacePick | null>(null);
  const markersRef = useRef<THREE.Group>(null);
  const sinceAim = useRef(0);

  const pickAtCrosshair = (): SurfacePick | null => {
    raycaster.setFromCamera(SCREEN_CENTER, camera);
    const hit = raycaster
      .intersectObjects(scene.children, true)
      .find(
        (h) => h.face && isRenderedMesh(h.object) && !isInside(h.object, markersRef.current)
      );
    if (!hit || !hit.face) return null;
    const normal = hit.face.normal.clone().transformDirection(hit.object.matrixWorld);
    if (normal.dot(raycaster.ray.direction) > 0) normal.negate();
    return { point: hit.point.clone(), normal };
  };

  // Live second point while one surface is picked
  useFrame((_, delta) => {
    if (picks.length !== 1) return;
    sinceAim.current += delta;
    if (sinceAim.current < AIM_INTERVAL_S) return;
    sinceAim.current = 0;
    setAim(pickAtCrosshair());
  });

  useEffect(() => {
    const handleMouseDown = (event: MouseEvent) => {
      // The first click only locks the pointer, it isn't a measurement
      if (!document.pointerLockElement) return;
      if (event.button === 2) {
        setPicks([]);
        return;
      }
      if (event.button !== 0) return;
      const next = pickAtCrosshair();
      if (!next) return;
      // A third click starts a new measurement
      setPicks((prev) => (prev.length === 1 ? [prev[0], next] : [next]));
      setAim(null);
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Backspace') setPicks([]);
    };
    window.addEventListener('mousedown', handleMouseDown);
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('mousedown', handleMouseDown);
      window.removeEventListener('keydown', handleKeyDown);
    };
    // pickAtCrosshair only reads camera/scene
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [camera, scene]);

  const second = picks[1] ?? (picks.length === 1 ? aim : null);
  const result = useMemo(
    () => (picks[0] && second ? measure(picks[0], second) : null),
    [picks, second]
  );

  useEffect(() => {
    const step = picks.length === 0 ? 'first' : picks.length === 1 ? 'second' : 'done';
    onReading({ step, result });
  }, [picks.length, result, onReading]);

  const lineColor = result?.kind === 'parallel' ? '#34c759' : '#ffcc00';
  const live = picks.length === 1;

  return (
    <group ref={markersRef}>
      {[...picks, ...(live && aim ? [aim] : [])].map((p, i) => (
        <mesh key={i} position={p.point} renderOrder={999}>
          <sphereGeometry args={[i === 0 ? 0.02 : 0.015, 12, 12]} />
          <meshBasicMaterial
            color={i === 0 ? '#ff3b30' : lineColor}
            depthTest={false}
            transparent={live && i === 1}
            opacity={live && i === 1 ? 0.7 : 1}
          />
        </mesh>
      ))}

      {result && (
        <>
          {/* The measured distance: from the first surface's plane, square to it */}
          <Line
            points={[result.from, result.to]}
            color={lineColor}
            lineWidth={live ? 1.5 : 2.5}
            depthTest={false}
            renderOrder={999}
          />
          {/* Thin line between the two picked points */}
          <Line
            points={[picks[0].point, result.to]}
            color='#ffffff'
            lineWidth={1}
            dashed
            dashSize={0.05}
            gapSize={0.03}
            depthTest={false}
            renderOrder={999}
          />
        </>
      )}
    </group>
  );
};

const isInside = (object: THREE.Object3D, root: THREE.Object3D | null) => {
  let current: THREE.Object3D | null = object;
  while (current) {
    if (current === root) return true;
    current = current.parent;
  }
  return false;
};
