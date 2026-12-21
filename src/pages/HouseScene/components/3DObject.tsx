import { useGLTF } from '@react-three/drei';
import { useCompoundBody, useTrimesh } from '@react-three/cannon';
import type { ThreeModel } from '../../../types';
import { useLayoutEffect, useMemo } from 'react';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { useThree } from '@react-three/fiber';
import { prepareModel } from '../utils/prepareModel';
import { applySurfaces, type SurfaceId } from '../materials/surfaces';
import { windows } from '../materials/windows';

const exteriorPlaster = new Set([
  'wall-f1-x+380--58', 'wall-f1-x-1120--56', 'wall-f1-y+20--67', 'wall-f1-y-920--67',
]);

interface PhysicsObjectProps {
  url: string;
  position?: [number, number, number];
  rotation?: [number, number, number];
  scale?: [number, number, number] | number;
  surfaces?: Record<string, SurfaceId>;
  nodeOffsets?: Record<string, [number, number, number]>;
  indoorReflections?: boolean;
  collisionBoxes?: ThreeModel['collisionBoxes'];
}

export const PhysicsObject = ({
  url,
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  scale = 1,
  surfaces,
  nodeOffsets,
  indoorReflections = false,
  collisionBoxes,
}: PhysicsObjectProps) => {
  const { scene } = useGLTF(url);

  // We clone the scene so that multiple instances of the same
  // model don't interfere with each other's transformations
  const gl = useThree((state) => state.gl);
  const copiedScene = useMemo(() => {
    const clone = scene.clone();
    // Drop the CAD frames and glass before building the visible house and its trimesh.
    if (url === '/3dmodels/house-finished.glb') {
      clone.getObjectByName('Main_Door')?.removeFromParent();
      for (const { frame, pane } of windows) {
        clone.getObjectByName(frame)?.removeFromParent();
        if (pane) clone.getObjectByName(pane)?.removeFromParent();
      }
      // The otherwise white exterior plaster has black borders baked into its atlas.
      clone.traverse(child => {
        if (child instanceof THREE.Mesh && exteriorPlaster.has(child.material.name)) {
          child.material = child.material.clone();
          child.material.map = null;
        }
      });
    }
    if (surfaces) applySurfaces(clone, surfaces);
    if (nodeOffsets) {
      Object.entries(nodeOffsets).forEach(([name, [x, y, z]]) => {
        clone.getObjectByName(name)?.position.add(new THREE.Vector3(x, y, z));
      });
    }
    prepareModel(clone, gl.capabilities.getMaxAnisotropy());
    return clone;
  }, [scene, gl, surfaces, nodeOffsets, url]);

  // The daytime sky alone gives polished chrome an almost uniform white
  // reflection. Use a room with dark surfaces and bright window highlights.
  useLayoutEffect(() => {
    if (!indoorReflections) return;
    const room = new RoomEnvironment();
    const generator = new THREE.PMREMGenerator(gl);
    const reflection = generator.fromScene(room);
    room.dispose();
    generator.dispose();

    const restore: (() => void)[] = [];
    copiedScene.traverse((child) => {
      if (!(child instanceof THREE.Mesh)) return;
      const original = child.material;
      if (!(original instanceof THREE.MeshStandardMaterial) || original.metalness < 0.8) return;
      const metal = original.clone();
      metal.envMap = reflection.texture;
      metal.envMapIntensity = 0.42;
      metal.roughness = Math.min(metal.roughness, 0.24);
      child.material = metal;
      restore.push(() => {
        child.material = original;
        metal.dispose();
      });
    });
    return () => {
      restore.forEach((reset) => reset());
      reflection.dispose();
    };
  }, [copiedScene, gl, indoorReflections]);

  return (
    <group>
      <primitive object={copiedScene} position={position} rotation={rotation} scale={scale} />
      {collisionBoxes ? (
        <BoxBody boxes={collisionBoxes} position={position} rotation={rotation} />
      ) : (
        <MeshBody copiedScene={copiedScene} position={position} rotation={rotation} />
      )}
    </group>
  );
};

type Placement = Required<Pick<PhysicsObjectProps, 'position' | 'rotation'>>;

function BoxBody({ boxes, position, rotation }: Placement & {
  boxes: NonNullable<ThreeModel['collisionBoxes']>;
}) {
  const [ref] = useCompoundBody<THREE.Group>(() => ({
    type: 'Static', position, rotation,
    shapes: boxes.map(box => ({ ...box, type: 'Box' as const })),
  }));
  return <group ref={ref} />;
}

function MeshBody({ copiedScene, position, rotation }: Placement & { copiedScene: THREE.Group }) {
  const { vertices, indices } = useMemo(() => {
    const combinedVertices: number[] = [];
    const combinedIndices: number[] = [];
    let offset = 0;

    // Apply basic transformations to the scene before calculating physics
    // This ensures the physics mesh matches the group's visual transform
    copiedScene.updateMatrixWorld();

    copiedScene.traverse((child) => {
      // glTF node extras keep fine decorative geometry out of Cannon's Int16 indices.
      if (child.userData.visualOnly) return;
      if ((child as THREE.Mesh).isMesh) {
        const mesh = child as THREE.Mesh;
        const geometry = mesh.geometry.index
          ? mesh.geometry
          : mesh.geometry.toNonIndexed();

        const positions = geometry.attributes.position.array;
        for (let i = 0; i < positions.length; i += 3) {
          const v = new THREE.Vector3(
            positions[i],
            positions[i + 1],
            positions[i + 2]
          );
          v.applyMatrix4(mesh.matrixWorld);
          combinedVertices.push(v.x, v.y, v.z);
        }

        const meshIndices = geometry.index?.array || [];
        for (let i = 0; i < meshIndices.length; i++) {
          combinedIndices.push(Number(meshIndices[i]) + offset);
        }
        offset += positions.length / 3;
      }
    });

    return {
      vertices: new Float32Array(combinedVertices),
      indices: new Uint32Array(combinedIndices),
    };
  }, [copiedScene]);

  const [physicsRef] = useTrimesh<THREE.Mesh>(() => ({
    args: [vertices as unknown as number[], indices as unknown as number[]],
    mass: 0,
    type: 'Static',
    position,
    rotation,
  }));

  return <mesh ref={physicsRef} visible={false} />;
}
