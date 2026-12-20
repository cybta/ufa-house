// src/components/Player.tsx
import * as THREE from 'three';
import { useEffect, useRef, useState } from 'react';
import { useSphere } from '@react-three/cannon';
import { useThree, useFrame } from '@react-three/fiber';
import { useProgress } from '@react-three/drei';

const SPEED = 5; // Reduced slightly for better control through narrow doors

// Body: a 167 cm person, eyes ~11 cm below the top of the head
const PLAYER_HEIGHT = 1.67;
const EYES_BELOW_TOP = 0.11;
const RADIUS = 0.25; // collision sphere, rests on the floor
const EYE_OFFSET = PLAYER_HEIGHT - EYES_BELOW_TOP - RADIUS; // above the sphere's centre

// Lens on 35 mm film; three.js fits the film to the wider side, so this sets
// the *horizontal* view on any screen shape: 17.5 mm = 90 deg, 15.5 mm = 97 deg.
// A wider view makes rooms feel deeper and more spacious, but too wide
// (~113 deg, the old fixed vertical FOV on an ultrawide) pushes nearby
// furniture away so it looks small and the player feels far taller than
// 1.67 m. Smaller number = wider view.
const FOCAL_LENGTH_MM = 15.5;

export const Player = ({ touring = false, onReady }: { touring?: boolean; onReady?: () => void }) => {
  const { camera, invalidate } = useThree();
  // Re-fit the lens whenever the window's shape changes
  const lensAspect = useRef(0);

  const [ref, api] = useSphere(() => ({
    mass: 1,
    type: 'Dynamic',
    position: [-3, 0.5, 8],
    args: [RADIUS], // 0.5 m wide helps clear doors
    fixedRotation: true,
    // Eliminating friction and bounciness globally for this object
    material: { friction: 0, restitution: 0 },
    linearDamping: 0.9, // High damping makes the movement feel "snappy" and stops sticking
  }));

  const velocity = useRef([0, 0, 0]);
  useEffect(
    () => api.velocity.subscribe((v) => (velocity.current = v)),
    [api.velocity]
  );

  const pos = useRef<number[] | null>(null);
  const loadedFrame = useRef<number | null>(null);
  useEffect(
    () => api.position.subscribe((p) => {
      // Continue through falling and settling, ignoring sub-millimetre jitter.
      const last = pos.current;
      if (!last || p.some((value, i) => Math.abs(value - last[i]) > 0.0001)) {
        pos.current = p;
        invalidate();
      }
    }),
    [api.position, invalidate]
  );

  const { moveForward, moveBackward, moveLeft, moveRight } =
    usePlayerControls(!onReady);
  // React state changes alone don't wake a demand-driven canvas.
  useEffect(() => {
    invalidate();
  }, [invalidate, moveForward, moveBackward, moveLeft, moveRight, touring, onReady]);

  useFrame(() => {
    if (touring) {
      api.velocity.set(0, velocity.current[1], 0);
      lensAspect.current = 0;
      return;
    }
    if (
      camera instanceof THREE.PerspectiveCamera &&
      camera.aspect !== lensAspect.current
    ) {
      lensAspect.current = camera.aspect;
      camera.setFocalLength(FOCAL_LENGTH_MM);
    }

    // 1. Position camera at player's "head"
    if (!pos.current) return;
    camera.position.set(pos.current[0], pos.current[1] + EYE_OFFSET, pos.current[2]);

    // Suspense handles the models. Floor and wall maps can still start loading
    // on mount. Render a complete frame at the physics position before revealing it.
    if (onReady) {
      const { active, total, errors } = useProgress.getState();
      if (active || errors.length) loadedFrame.current = null;
      else if (loadedFrame.current === total) onReady();
      else loadedFrame.current = total;
      return;
    }

    if (moveForward || moveBackward || moveLeft || moveRight) invalidate();
    const direction = new THREE.Vector3(
      Number(moveRight) - Number(moveLeft), 0, Number(moveBackward) - Number(moveForward)
    );
    direction
      .normalize()
      .multiplyScalar(SPEED)
      .applyEuler(camera.rotation);

    // 3. APPLY VELOCITY
    // We only set X and Z. We keep the current Y velocity so gravity still works.
    api.velocity.set(direction.x, velocity.current[1], direction.z);
  });

  return (
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    <mesh ref={ref as any}>
      <sphereGeometry args={[RADIUS]} />
      <meshStandardMaterial color='hotpink' visible={false} />
    </mesh>
  );
};

function usePlayerControls(enabled: boolean) {
  const [actions, setActions] = useState({
    moveForward: false,
    moveBackward: false,
    moveLeft: false,
    moveRight: false,
    jump: false,
  });

  useEffect(() => {
    if (!enabled) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.code === 'KeyW')
        setActions((prev) => ({ ...prev, moveForward: true }));
      if (e.code === 'KeyS')
        setActions((prev) => ({ ...prev, moveBackward: true }));
      if (e.code === 'KeyA')
        setActions((prev) => ({ ...prev, moveLeft: true }));
      if (e.code === 'KeyD')
        setActions((prev) => ({ ...prev, moveRight: true }));
      if (e.code === 'Space') setActions((prev) => ({ ...prev, jump: true }));
    };

    const handleKeyUp = (e: KeyboardEvent) => {
      if (e.code === 'KeyW')
        setActions((prev) => ({ ...prev, moveForward: false }));
      if (e.code === 'KeyS')
        setActions((prev) => ({ ...prev, moveBackward: false }));
      if (e.code === 'KeyA')
        setActions((prev) => ({ ...prev, moveLeft: false }));
      if (e.code === 'KeyD')
        setActions((prev) => ({ ...prev, moveRight: false }));
      if (e.code === 'Space') setActions((prev) => ({ ...prev, jump: false }));
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('keyup', handleKeyUp);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('keyup', handleKeyUp);
    };
  }, [enabled]);

  return actions;
}
