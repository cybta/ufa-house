import { useEffect, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { isRenderedMesh } from '../utils/raycast';
import { registerWalls, wallNameOf } from '../materials/wallFinishes';

interface WallPainterProps {
  // Off while a menu is open or the measure tool is active
  enabled: boolean;
  // The wall at the crosshair (within reach), or null
  onAim: (wall: string | null) => void;
  // [E] pressed while aiming at a wall
  onOpen: (wall: string) => void;
}

const REACH_M = 4;
const AIM_INTERVAL_S = 0.12; // ~8 checks a second is plenty for a hint
const SCREEN_CENTER = new THREE.Vector2(0, 0);
// One shared ray (only one player), limited to arm's reach
const raycaster = new THREE.Raycaster(undefined, undefined, 0, REACH_M);

const isSeeThrough = (object: THREE.Object3D) => {
  const material = (object as THREE.Mesh).material as THREE.Material;
  return !Array.isArray(material) && material.transparent;
};

// Looks for the wall in front of the player and opens the finish menu on [E].
// Furniture in front of a wall blocks it, like it would in real life.
export const WallPainter = ({ enabled, onAim, onOpen }: WallPainterProps) => {
  const { camera, scene } = useThree();
  const aimed = useRef<string | null>(null);
  const sinceCheck = useRef(0);
  const registered = useRef(false);

  useFrame((_, delta) => {
    // The house loads asynchronously: keep looking until its walls appear
    if (!registered.current) registered.current = registerWalls(scene) > 0;

    sinceCheck.current += delta;
    if (sinceCheck.current < AIM_INTERVAL_S) return;
    sinceCheck.current = 0;

    let wall: string | null = null;
    if (enabled && document.pointerLockElement) {
      raycaster.setFromCamera(SCREEN_CENTER, camera);
      // Aim through see-through surfaces (glass, the TV unit's light-spill
      // planes on the wall) so the wall behind them can still be changed
      const hit = raycaster
        .intersectObjects(scene.children, true)
        .find((h) => isRenderedMesh(h.object) && !isSeeThrough(h.object));
      wall = hit ? wallNameOf(hit.object) : null;
    }
    if (wall !== aimed.current) {
      aimed.current = wall;
      onAim(wall);
    }
  });

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.code === 'KeyE' && enabled && aimed.current) {
        onOpen(aimed.current);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [enabled, onOpen]);

  return null;
};
