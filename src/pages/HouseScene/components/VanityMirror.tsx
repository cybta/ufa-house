import { useLayoutEffect, useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { Reflector } from 'three/addons/objects/Reflector.js';

// The countertop spans world Z 8.350 (left) to 7.140 (right).
// Allow for the 1 mm bevel on both sides of each outline.
const vanityWidth = 1.21;
const edge = 0.001;
const gap = 0.04;
const panelWidth = 0.362;
const width = vanityWidth - panelWidth - gap - 4 * edge;
const panelOffset = (width + panelWidth) / 2 + gap + 2 * edge;
const height = 0.92;
const radius = 0.105;
const centre = new THREE.Vector3(-6.98, 2.22, 8.35 - width / 2 - edge);

function outline(inset: number, w = width, h = height, corner = radius) {
  const x = w / 2 - corner;
  const y = h / 2 - corner;
  const r = corner - inset;
  const quarter = Math.PI / 2;
  const shape = new THREE.Shape();
  shape.moveTo(x + r, y);
  shape.absarc(x, y, r, 0, quarter, false);
  shape.absarc(-x, y, r, quarter, 2 * quarter, false);
  shape.absarc(-x, -y, r, 2 * quarter, 3 * quarter, false);
  shape.absarc(x, -y, r, 3 * quarter, 4 * quarter, false);
  shape.closePath();
  return shape;
}

const rim = outline(0);
const glass = outline(0.004);
const bevel = { depth: 0.012, bevelThickness: edge, bevelSize: edge, bevelSegments: 3 };

// The rear LED strip washes the tile, with the same falloff around each corner.
// Add in linear light so the grout and stone texture still show through.
const wash = {
  uniforms: { halfSize: { value: new THREE.Vector2(width / 2, height / 2) }, radius: { value: radius } },
  vertexShader: `
    varying vec2 local;
    void main() {
      local = position.xy;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
    }`,
  fragmentShader: `
    varying vec2 local;
    uniform vec2 halfSize;
    uniform float radius;
    void main() {
      vec2 q = abs(local) - halfSize + radius;
      float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
      float light = exp(-abs(d + 0.012) / 0.042) * (1.0 - smoothstep(0.13, 0.2, d));
      // AdditiveBlending multiplies RGB by alpha. Fade both the wash and its mask.
      gl_FragColor = vec4(2.4, 1.33, 0.54, light);
    }`,
};

// A slim champagne reveal follows the walnut panel around the curved shoulders.
const panelEdge = outline(0, panelWidth, height, radius);
const shelfWidth = 0.32;
const panelBevel = { ...bevel, depth: 0.006 };

function WalnutShelves() {
  const { materials } = useGLTF('/3dmodels/utility-vanity.glb');
  const { scene: decor } = useGLTF('/3dmodels/vanity-decor.glb');
  const panel = useMemo(() => {
    const geometry = new THREE.ExtrudeGeometry(outline(0.003, panelWidth, height, radius), bevel);
    // Turn the cut vertically and wrap it onto the eased sides.
    const { position, uv } = geometry.attributes;
    for (let i = 0; i < position.count; i++) {
      uv.setXY(i, 0.5 + position.getY(i) / 2.4,
        0.5 + (position.getX(i) + position.getZ(i)) / 1.2);
    }
    return geometry;
  }, []);
  // 21.5 cm clear between boards, with space above the top shelf.
  const boards = useMemo(() => [-0.334, -0.087, 0.16].map((level, index) => {
    const geometry = new RoundedBoxGeometry(shelfWidth, 0.032, 0.16, 3, 0.003);
    // Sample different cuts of the vanity's walnut, keeping the grain horizontal
    // and the same physical texture scale on the faces and narrow edges.
    const uv = geometry.attributes.uv;
    const dimensions = [[0.16, 0.032], [shelfWidth, 0.16], [shelfWidth, 0.032]];
    for (let i = 0; i < uv.count; i++) {
      // BoxGeometry emits the two sides, top/bottom, then front/back.
      const [w, h] = dimensions[Math.floor(3 * i / uv.count)];
      uv.setXY(i, 0.08 + index * 0.24 + uv.getX(i) * w / 2.4,
        0.12 + index * 0.29 + uv.getY(i) * h / 1.2);
    }
    return { level, geometry };
  }), []);

  return (
    <group position-x={panelOffset}>
      <primitive object={decor} />
      <mesh position-z={0.002}>
        <extrudeGeometry args={[panelEdge, panelBevel]} />
        <meshStandardMaterial color="#c5a36d" metalness={0.68} roughness={0.31} />
      </mesh>
      <mesh geometry={panel} material={materials['Satin walnut']} position-z={0.009}
        castShadow receiveShadow />
      {boards.map(({ level, geometry }) => (
        <mesh key={level} geometry={geometry} material={materials['Satin walnut']}
          position={[0, level, 0.1]} castShadow receiveShadow />
      ))}
    </group>
  );
}

export function VanityMirror() {
  const group = useRef<THREE.Group>(null);
  const mirror = useMemo(() => new Reflector(new THREE.ShapeGeometry(glass, 20), {
    textureWidth: 1280, textureHeight: 1280, multisample: 2,
    color: new THREE.Color(0.46, 0.47, 0.47), clipBias: 0.0003,
  }), []);

  useLayoutEffect(() => () => {
    mirror.geometry.dispose();
    mirror.dispose();
  }, [mirror]);

  useFrame(({ camera, gl }) => {
    // Skip the second scene render outside the utility room and its doorway.
    const { x, y, z } = camera.position;
    const visible = y < 3.4 && x > -6.98 && x < -4.1 && z > 4 && z < 8.9;
    if (group.current && group.current.visible !== visible) {
      group.current.visible = visible;
      // The walnut shelves in this group cast shadows.
      gl.shadowMap.needsUpdate = true;
    }
  });

  return (
    <group ref={group} position={centre} rotation={[0, Math.PI / 2, 0]}>
      <WalnutShelves />
      {/* N8AO must shade the tiles continuously across the additive light helper. */}
      <mesh position-z={0.002} raycast={() => null} userData={{ treatAsOpaque: true }}>
        <planeGeometry args={[width + 0.4, height + 0.4]} />
        <shaderMaterial {...wash} transparent blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
      <mesh position-z={0.028}>
        <extrudeGeometry args={[rim, bevel]} />
        <meshStandardMaterial color="#c5a36d" metalness={0.68} roughness={0.31} />
      </mesh>
      <primitive object={mirror} position-z={0.042} />
    </group>
  );
}
