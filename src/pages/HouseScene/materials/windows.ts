import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export interface WindowOpening {
  frame: string;
  pane?: string;
  // Midpoint of the original opening at its base. Local +Z points into the room.
  position: [number, number, number];
  yaw: number;
  width: number;
  height: number;
  stair?: boolean;
}

export const windows: WindowOpening[] = [
  { frame: 'Body66', pane: 'Terrace_Window', position: [-9.05, .6, -.025], yaw: 0, width: 1.4, height: 2.1 },
  { frame: 'Body58', pane: 'Terrace_Door', position: [-6.05, .6, -.025], yaw: 0, width: 1.6, height: 2.1 },
  { frame: 'Body84', pane: 'F1_Bathroom_Window_(1)', position: [-9.05, .6, 9.025], yaw: Math.PI, width: 1.4, height: 2 },
  { frame: 'Body17', pane: 'F1_Bathroom_Window', position: [-5.95, .6, 9.025], yaw: Math.PI, width: 1.4, height: 2 },
  { frame: 'Body91', pane: 'Body92', position: [-9, 3.6, -.025], yaw: 0, width: 1.3, height: 2 },
  { frame: 'Body89', pane: 'Body90', position: [-6, 3.6, -.025], yaw: 0, width: 1.3, height: 2 },
  { frame: 'Body87', pane: 'Body88', position: [-9, 3.6, 9.025], yaw: Math.PI, width: 1.3, height: 2 },
  { frame: 'Body31', pane: 'Body86', position: [-6, 3.6, 9.025], yaw: Math.PI, width: 1.3, height: 2 },
  // The concrete landing is already 122 mm below the opening.
  { frame: 'Body73', position: [-11.025, 2, 5], yaw: Math.PI / 2, width: .8, height: 2.086, stair: true },
];

const finishes = {
  pvc: { color: '#e8e7e1', roughness: .36 },
  lining: { color: '#f5f4ed', roughness: .78 },
  hardware: { color: '#cccac2', roughness: .29, metalness: .28 },
  seal: { color: '#282a2b', roughness: .68 },
  alloy: { color: '#b7bab9', roughness: .35, metalness: .55 },
  glass: { color: '#afdaec', roughness: .06, transparent: true, opacity: .13,
    side: THREE.DoubleSide, depthWrite: false },
};
type Finish = keyof typeof finishes;

export function makeWindow({ width, height, stair }: WindowOpening) {
  const parts = new Map<Finish, THREE.BufferGeometry[]>();
  function add(key: Finish, shape: THREE.BufferGeometry, x: number, y: number, z: number) {
    const group = parts.get(key) ?? [];
    group.push((shape.index ? shape.toNonIndexed() : shape).translate(x, y, z));
    parts.set(key, group);
  }
  function box(key: Finish, w: number, h: number, d: number, x: number, y: number, z: number, radius = .0015) {
    add(key, new RoundedBoxGeometry(w, h, d, 1, radius), x, y, z);
  }
  function rim(key: Finish, x: number, w: number, h: number, band: number, depth: number, z: number) {
    for (const sign of [-1, 1]) {
      box(key, band, h, depth, x + sign * (w - band) / 2, mid, z);
      box(key, w - 2 * band, band, depth, x, mid + sign * (h - band) / 2, z);
    }
  }

  // Keep the lintel fixed. The 70 mm includes the projecting, rounded sill cap.
  const base = stair ? .02 : .07;
  const h = height - base;
  const mid = base + h / 2;
  if (!stair) box('lining', width, base - .02, .35, 0, (base - .02) / 2, 0);
  box('pvc', width, .02, .255, 0, base - .01, .0875, .003);
  box('pvc', width + .052, .031, .025, 0, base - .0155, .211, .004);
  box('alloy', width, .012, .15, 0, base - .006, -.115);
  // Thin white liners cover the room-side reveals up to the frame.
  for (const sign of [-1, 1]) {
    box('lining', .009, h, .145, sign * (width - .009) / 2, mid, .103);
  }
  box('lining', width - .018, .009, .145, 0, height - .0045, .103);

  rim('pvc', 0, width, h, .052, .074, 0);
  const split = stair ? -width / 2 : width * .025;
  if (!stair) box('pvc', .074, h - .104, .074, split, mid, 0);

  function glaze(x: number, w: number, paneHeight: number, z: number) {
    // Recessed beads, rubber gaskets and the spacer between the two glass faces.
    rim('alloy', x, w, paneHeight, .012, .023, z);
    for (const side of [-1, 1]) {
      rim('pvc', x, w, paneHeight, .015, .019, z + side * .024);
      rim('seal', x, w - .03, paneHeight - .03, .006, .009, z + side * .016);
    }
    // A single optical surface avoids stacking transparent panes in the renderer.
    add('glass', new THREE.PlaneGeometry(w - .023, paneHeight - .023), x, mid, z);
  }

  if (!stair) {
    const left = -width / 2 + .052, right = split - .037;
    glaze((left + right) / 2, right - left, h - .104, 0);
  }
  const left = stair ? -width / 2 + .029 : split + .012;
  const right = width / 2 - .029;
  const sash = right - left;
  const center = (left + right) / 2;
  rim('seal', center, sash + .006, h - .052, .025, .004, .039);
  rim('pvc', center, sash, h - .058, .068, .036, .059);
  rim('pvc', center, sash - .05, h - .108, .043, .063, .0095);
  glaze(center, sash - .136, h - .194, .039);

  for (const y of [base + .145, height - .145]) {
    box('alloy', .034, .092, .019, right, y, .048);
    add('hardware', new THREE.CylinderGeometry(.011, .011, .119, 18), right + .01, y, .063);
    box('alloy', .018, .003, .019, right + .01, y, .064);
  }
  const handle = left + .033;
  box('hardware', .032, .071, .013, handle, mid, .083, .006);
  add('alloy', new THREE.CylinderGeometry(.011, .011, .008, 20).rotateX(Math.PI / 2), handle, mid, .092);
  box('hardware', .018, .022, .047, handle, mid, .117, .008);
  add('hardware', new RoundedBoxGeometry(.019, .137, .023, 2, .009).rotateZ(.31),
    handle + .018, mid - .055, .14);

  return Array.from(parts, ([key, shapes]) => ({
    key, geometry: mergeGeometries(shapes), material: finishes[key],
  }));
}
