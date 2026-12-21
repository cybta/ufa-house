import { useCompoundBody } from '@react-three/cannon';
import { useTexture } from '@react-three/drei';
import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { makeDoor, openings, type Opening } from '../materials/doors';
import { isRenderedMesh } from '../utils/raycast';

type DoorProps = { opening: Opening; open: boolean; touring: boolean; oak: THREE.Texture };

function Door({ opening, open, touring, oak }: DoorProps) {
  const { position, yaw, hinge, name } = opening;
  const { frame, leaf, pivot, w, h, mid, thickness } = useMemo(() => makeDoor(opening, oak), [opening, oak]);
  const joint = useRef<THREE.Group>(null);
  const progress = useRef(0);
  const moving = useRef(false);
  // Place the physical origin on the hinge too. Cannon uses world coordinates.
  const [body, api] = useCompoundBody<THREE.Group>(() => ({
    type: 'Kinematic',
    position: [position[0] + pivot * Math.cos(yaw), position[1], position[2] - pivot * Math.sin(yaw)],
    rotation: [0, yaw, 0],
    shapes: [{ type: 'Box', args: [w, h, thickness], position: [-pivot, mid, -thickness / 2] }],
  }));

  useFrame(({ invalidate, gl }, dt) => {
    const target = open || touring ? 1 : 0;
    if (progress.current === target || !joint.current) return;
    // The first demand-rendered frame can include minutes of idle time.
    const step = touring ? 1 : (moving.current ? dt : 0) / .77;
    const t = progress.current = THREE.MathUtils.clamp(progress.current + (target ? step : -step), 0, 1);
    moving.current = t !== target;
    const angle = hinge * Math.PI / 2 * t * t * (3 - 2 * t);
    joint.current.rotation.y = angle;
    api.rotation.set(0, yaw + angle, 0);
    gl.shadowMap.needsUpdate = true;
    invalidate();
  });

  function meshes(parts: typeof frame) {
    return parts.map(({ key, geometry, ...finish }) => (
      <mesh key={key} geometry={geometry} castShadow receiveShadow userData={{ door: name }}>
        <meshStandardMaterial {...finish} />
      </mesh>
    ));
  }
  return <>
    <group ref={body} />
    <group name={name + ' door'} position={position} rotation-y={yaw}>
      {meshes(frame)}
      <group ref={joint} position-x={pivot}>
        <group position-x={-pivot}>{meshes(leaf)}</group>
      </group>
    </group>
  </>;
}

const center = new THREE.Vector2();
const ray = new THREE.Raycaster(undefined, undefined, 0, 2.4);

export function Doors({ enabled, touring, onHint }: {
  enabled: boolean;
  touring: boolean;
  onHint: (hint: string | null) => void;
}) {
  const texture = useTexture('/textures/door-oak.jpg');
  const oak = useMemo(() => {
    const map = texture.clone();
    map.colorSpace = THREE.SRGBColorSpace;
    map.anisotropy = 8;
    return map;
  }, [texture]);
  useEffect(() => () => oak.dispose(), [oak]);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const { scene, camera, invalidate } = useThree();
  const doors = useRef<THREE.Group>(null);
  const lastHint = useRef<string | null>(null);

  function target() {
    if (!enabled || !document.pointerLockElement || !doors.current) return null;
    camera.updateMatrixWorld();
    ray.setFromCamera(center, camera);
    // Only check the rest of the house for occlusion when a door is in reach.
    if (!ray.intersectObject(doors.current).length) return null;
    const hit = ray.intersectObjects(scene.children).find(({ object }) => isRenderedMesh(object)
      && !(object as THREE.Mesh<THREE.BufferGeometry, THREE.Material>).material.transparent);
    return hit?.object.userData.door as string | undefined;
  }

  useFrame(() => {
    const name = target();
    const hint = name ? (open[name] ? '[E] Close door' : '[E] Open door') : null;
    if (lastHint.current !== hint) {
      lastHint.current = hint;
      onHint(hint);
    }
  });

  useEffect(() => {
    const keyDown = (event: KeyboardEvent) => {
      if (event.code !== 'KeyE' || event.altKey || event.ctrlKey || event.metaKey) return;
      const name = target();
      if (!name) return;
      event.stopImmediatePropagation();
      if (!event.repeat) setOpen(prev => ({ ...prev, [name]: !prev[name] }));
    };
    document.addEventListener('pointerlockchange', invalidateScene);
    function invalidateScene() { invalidate(); }
    window.addEventListener('keydown', keyDown, true);
    return () => {
      document.removeEventListener('pointerlockchange', invalidateScene);
      window.removeEventListener('keydown', keyDown, true);
    };
  });

  return <group ref={doors}>
    {openings.map(opening => <Door key={opening.name} opening={opening}
      open={!!open[opening.name]} touring={touring} oak={oak} />)}
  </group>;
}
