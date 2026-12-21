import { useMemo } from 'react';
import { useBox } from '@react-three/cannon';
import type { Group } from 'three';
import { makeWindow, windows, type WindowOpening } from '../materials/windows';

function HouseWindow({ opening }: { opening: WindowOpening }) {
  const { position, yaw, width, height } = opening;
  const parts = useMemo(() => makeWindow(opening), [opening]);
  const [body] = useBox<Group>(() => ({
    type: 'Static',
    args: [width, height, .074],
    position: [position[0], position[1] + height / 2, position[2]],
    rotation: [0, yaw, 0],
  }));
  return <>
    <group ref={body} />
    <group name={'Window ' + opening.frame} position={position} rotation-y={yaw}>
      {parts.map(({ key, geometry, material }) => (
        <mesh key={key} geometry={geometry} castShadow={key !== 'glass'} receiveShadow={key !== 'glass'}>
          <meshStandardMaterial {...material} />
        </mesh>
      ))}
    </group>
  </>;
}

export function Windows() {
  return windows.map(opening => <HouseWindow key={opening.frame} opening={opening} />);
}
