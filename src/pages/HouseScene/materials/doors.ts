import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export interface Opening {
  name: string;
  // Centre on the wall face the leaf swings towards. Local +Z faces this way.
  position: [number, number, number];
  yaw: number;
  hinge: 1 | -1;
  width: number;
  depth: number;
  inset?: boolean;
  steel?: boolean;
}

export const openings: Opening[] = [
  { name: 'Entrance', position: [-3.8, .6, 4.85], yaw: Math.PI / 2, hinge: 1, width: .9, depth: .134, inset: true, steel: true },
  { name: 'Vestibule', position: [-5.95, .6, 4.85], yaw: -Math.PI / 2, hinge: -1, width: .9, depth: .12 },
  { name: 'Guest', position: [-7.66, .6, 6.15], yaw: 0, hinge: 1, width: .88, depth: .12, inset: true },
  { name: 'Utility', position: [-6.44, .6, 6.02], yaw: 0, hinge: -1, width: .78, depth: .12 },
  { name: 'Bedroom A', position: [-7.46, 3.6, 3.81], yaw: Math.PI, hinge: -1, width: .78, depth: .29 },
  { name: 'Bedroom B', position: [-7.46, 3.6, 6.05], yaw: 0, hinge: 1, width: .78, depth: .15 },
  { name: 'Bedroom C', position: [-6.36, 3.6, 3.98], yaw: Math.PI, hinge: 1, width: .78, depth: .12 },
  { name: 'Office', position: [-6.36, 3.6, 6.02], yaw: 0, hinge: -1, width: .78, depth: .12 },
  { name: 'Bathroom', position: [-5.7, 3.6, 4.59], yaw: Math.PI / 2, hinge: 1, width: .68, depth: .12 },
];

const finishes = {
  oak: ['#d3c4b8', .46, 0],
  reveal: ['#523721', .68, 0],
  nickel: ['#dad6ce', .26, .8],
  graphite: ['#575754', .52, .23],
  ivory: ['#eeeae2', .43, .06],
  black: ['#202022', .32, .48],
  seal: ['#101010', .75, 0],
} as const;
type Finish = keyof typeof finishes;

// Batch the joinery and fittings by finish, keeping the frame and leaf independent.
class Parts {
  pieces = new Map<Finish, THREE.BufferGeometry[]>();

  add(material: Finish, shape: THREE.BufferGeometry, x: number, y: number, z: number) {
    const pieces = this.pieces.get(material) ?? [];
    pieces.push((shape.index ? shape.toNonIndexed() : shape).translate(x, y, z));
    this.pieces.set(material, pieces);
  }

  box(material: Finish, w: number, h: number, d: number, x: number, y: number, z: number, bevel = .0015) {
    const shape = new RoundedBoxGeometry(w, h, d, 1, bevel);
    if (material === 'oak') {
      // The oak photograph runs horizontally. Cut each board along the grain.
      const { position, uv, normal } = shape.attributes;
      const offset = ((this.pieces.get(material)?.length ?? 0) * .319) % .75;
      for (let i = 0; i < position.count; i++) {
        const along = h > w ? position.getY(i) : position.getX(i);
        const across = Math.abs(normal.getZ(i)) < .5 ? position.getZ(i)
          : h > w ? position.getX(i) : position.getY(i);
        uv.setXY(i, .5 + along / 2.4, .13 + offset + across / 1.2);
      }
    }
    this.add(material, shape, x, y, z);
  }

  pin(material: Finish, r: number, length: number, x: number, y: number, z: number, vertical = false) {
    const shape = new THREE.CylinderGeometry(r, r, length, 24);
    if (!vertical) shape.rotateX(Math.PI / 2);
    this.add(material, shape, x, y, z);
  }

  build(oak: THREE.Texture) {
    return Array.from(this.pieces, ([key, parts]) => {
      const [color, roughness, metalness] = finishes[key];
      return { key, geometry: mergeGeometries(parts), color, roughness, metalness,
        map: key === 'oak' ? oak : null };
    });
  }
}

export function makeDoor({ width, depth, hinge, inset, steel }: Opening, oak: THREE.Texture) {
  const frame = new Parts(), leaf = new Parts();
  const trim = steel ? 'graphite' : 'oak';
  const metal = steel ? 'black' : 'nickel';
  const jamb = steel ? .047 : .035;
  const thickness = steel ? .104 : .04;
  const gap = steel ? .008 : .004;
  const w = width - 2 * (jamb + gap);
  const h = 2.1 - jamb - .014;
  const mid = h / 2 + .01;
  const pivot = hinge * w / 2;

  function surround(finish: Finish, outer: number, top: number, band: number, d: number, z: number) {
    for (const side of [-1, 1]) {
      frame.box(finish, band, top, d, side * (outer - band) / 2, top / 2, z);
    }
    frame.box(finish, outer - 2 * band, band, d, 0, top - band / 2, z);
  }
  surround(trim, width, 2.1, jamb, depth, -depth / 2);
  surround(trim, width - 2 * jamb, 2.1 - jamb, .014, .022, -thickness - .014);
  surround('seal', width - 2 * jamb, 2.1 - jamb, .012, .003, -thickness - .0015);
  if (!inset) {
    for (const z of [.007, -depth - .007]) {
      surround('oak', width + .09, 2.145, .07, .014, z);
    }
  }

  // Leaf coordinates are centred on the slab, with the pull face at z=0.
  const latch = -hinge * (w / 2 - .064);
  if (steel) {
    leaf.box('black', w, h, thickness - .018, 0, mid, -thickness / 2);
    leaf.box('ivory', w - .01, h - .01, .01, 0, mid, -thickness + .005);
    leaf.box('graphite', w, h, .01, 0, mid, -.005);
    for (let i = 0; i < 5; i++) {
      leaf.box('black', .003, h - .004, .001, hinge * (.125 + i * .021), mid, 0, .0003);
    }
    frame.box('black', width - 2 * jamb, .009, depth, 0, .0045, -depth / 2);
  } else {
    const stile = .118;
    const panel = w - 2 * stile;
    leaf.box('reveal', w - .004, h - .004, .032, 0, mid, -.02);
    for (const side of [-1, 1]) {
      leaf.box('oak', stile, h, thickness, side * (w - stile) / 2, mid, -.02);
    }
    for (let i = 0; i < 11; i++) {
      const rail = i === 0 || i === 10;
      leaf.box('oak', panel - .002, h / 11 - .002, rail ? .04 : .037,
        0, .01 + (i + .5) * h / 11, -.02, .002);
    }
  }

  for (const y of steel ? [.18, 1.44, 1.87] : [.25, 1.8]) {
    const r = steel ? .014 : .007;
    for (const side of [-1, 1]) frame.pin(metal, r, .054, pivot, y + side * .028, .003, true);
    frame.pin('black', r * .94, .002, pivot, y, .003, true);
  }
  for (const side of [-1, 1]) {
    const face = (distance: number) => side === 1 ? distance : -thickness - distance;
    if (steel) {
      leaf.pin(metal, .017, .008, 0, 1.54, face(.004));
      leaf.pin('seal', .01, .002, 0, 1.54, face(.009));
      for (const y of [.91, 1.3]) {
        leaf.box(metal, .062, .079, .012, latch, y, face(.006), .006);
        leaf.pin('nickel', .013, .006, latch, y, face(.014));
        leaf.box('seal', .004, .016, .002, latch, y, face(.018));
      }
    }
    leaf.box(metal, .054, .054, .009, latch, 1, face(.0045), .004);
    leaf.pin(metal, .018, .009, latch, 1, face(.013));
    leaf.pin(metal, .011, .04, latch, 1, face(.034));
    leaf.box(metal, .132, .019, .022, latch + hinge * .055, 1, face(.055), .008);
  }
  leaf.box(metal, .002, .154, .021, -pivot, 1, -thickness / 2);
  return { frame: frame.build(oak), leaf: leaf.build(oak), pivot, w, h, mid, thickness };
}
