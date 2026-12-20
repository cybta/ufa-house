import { CatmullRomCurve3, Vector3 } from 'three';
import type { Shot } from './tour';

type XZ = [number, number];

interface Room {
  floor: number; // floor height (y)
  // Inside wall faces: x0, x1, z0, z1 (measured from house-finished.glb)
  bounds: [number, number, number, number];
  // Two points the camera passes on the way in: before and just after the doorway
  door: [XZ, XZ];
  // Ellipse the camera moves on while it turns; defaults to the room inset 0.6 m
  eye?: { center?: XZ; radius?: XZ };
  wallSeconds?: number; // time spent turning from one wall to the next
  // Lens in mm (default 18). Smaller = wider: small rooms use 12-14 so a whole wall fits
  focalLength?: number;
}

const EYE_HEIGHT = 1.5; // above the floor
const LOOK_HEIGHT = 1.1; // look slightly down, so furniture stays in frame
const ENTRY_SECONDS = 3;
const WALL_SECONDS = 4;
const DWELL = 0.55; // 0 = constant turn, towards 1 = longer pause on each wall

const smooth = (k: number) => k * k * (3 - 2 * k);

// Walk in through the door, then turn through all four walls. While the camera
// looks at a wall it backs off towards the opposite one, so the whole wall fits.
function roomSweep(name: string, room: Room): Shot {
  const [x0, x1, z0, z1] = room.bounds;
  const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
  const [ex, ez] = room.eye?.center ?? [cx, cz];
  const [rx, rz] = room.eye?.radius ??
    [Math.max(0.1, (x1 - x0) / 2 - 0.6), Math.max(0.1, (z1 - z0) / 2 - 0.6)];
  const eyeY = room.floor + EYE_HEIGHT, lookY = room.floor + LOOK_HEIGHT;
  const wallSeconds = room.wallSeconds ?? WALL_SECONDS;
  const turnSeconds = 4 * wallSeconds;

  // Start on the wall across from the door.
  const [outside, inside] = room.door;
  const dx = cx - inside[0], dz = cz - inside[1];
  const start = Math.abs(dx) > Math.abs(dz)
    ? (dx > 0 ? 0 : Math.PI)
    : (dz > 0 ? Math.PI / 2 : -Math.PI / 2);

  const facing = (angle: number, eye: Vector3, focus: Vector3) => {
    const c = Math.cos(angle), s = Math.sin(angle);
    eye.set(ex - c * rx, eyeY, ez - s * rz);
    // The point on the wall straight ahead of the room's centre
    const toX = Math.abs(c) > 1e-6 ? ((c > 0 ? x1 : x0) - cx) / c : Infinity;
    const toZ = Math.abs(s) > 1e-6 ? ((s > 0 ? z1 : z0) - cz) / s : Infinity;
    const reach = Math.min(toX, toZ);
    focus.set(cx + c * reach, lookY, cz + s * reach);
  };

  const firstEye = new Vector3(), firstFocus = new Vector3();
  facing(start, firstEye, firstFocus);
  const entry = new CatmullRomCurve3([
    new Vector3(outside[0], eyeY, outside[1]),
    new Vector3(inside[0], eyeY, inside[1]),
    firstEye,
  ]);

  return {
    name,
    seconds: ENTRY_SECONDS + turnSeconds,
    focalLength: room.focalLength,
    pose: (t, eye, focus) => {
      const time = t * (ENTRY_SECONDS + turnSeconds);
      if (time < ENTRY_SECONDS) {
        entry.getPointAt(smooth(time / ENTRY_SECONDS), eye);
        focus.copy(firstFocus);
        return;
      }
      // Turn right through 360 degrees, slowing down on each wall.
      const k = (time - ENTRY_SECONDS) / turnSeconds;
      const turn = k - DWELL * Math.sin(8 * Math.PI * k) / (8 * Math.PI);
      facing(start + 2 * Math.PI * turn, eye, focus);
    },
  };
}

const F1 = 0.6, F2 = 3.6;

export const roomTours = [
  // The front vestibule and the hall up to the stairs
  { id: 'entrance', label: 'Entrance', floor: 'First floor', shot: roomSweep('Entrance', {
    floor: F1, bounds: [-8.6, -4.15, 4.05, 5.85],
    door: [[-2.8, 4.8], [-4.7, 4.8]], eye: { radius: [1.9, 0.2] }, focalLength: 13,
  }) },
  { id: 'open-space', label: 'Open space', floor: 'First floor', shot: roomSweep('Open space', {
    floor: F1, bounds: [-10.85, -4.15, 0.2, 3.65],
    // Keep out of the tall kitchen units on the east wall
    door: [[-7.25, 4.6], [-7.25, 3.2]], eye: { radius: [1.9, 1] }, wallSeconds: 5,
  }) },
  { id: 'utility', label: 'Utility room', floor: 'First floor', shot: roomSweep('Utility room', {
    floor: F1, bounds: [-7.2, -4.15, 6.15, 8.75],
    door: [[-6.2, 5.2], [-6.2, 6.5]], eye: { radius: [0.9, 0.8] }, focalLength: 13,
  }) },
  { id: 'guest', label: 'Guest room', floor: 'First floor', shot: roomSweep('Guest room', {
    floor: F1, bounds: [-10.85, -7.45, 6.15, 8.75],
    door: [[-7.7, 5.2], [-7.7, 6.5]],
  }) },
  { id: 'bathroom', label: 'Bathroom', floor: 'Second floor', shot: roomSweep('Bathroom', {
    floor: F2, bounds: [-5.6, -4.15, 4.1, 6.45],
    // Small room: a wider lens, and use the full length of the room
    door: [[-6.4, 4.6], [-5.2, 4.6]], eye: { radius: [0.4, 0.85] }, focalLength: 12,
  }) },
  { id: 'office', label: 'Office', floor: 'Second floor', shot: roomSweep('Office', {
    floor: F2, bounds: [-7.15, -4.15, 6.15, 8.75],
    // Stay north of the bathroom's corner, which cuts into the room
    door: [[-6.3, 5.2], [-6.3, 6.5]], eye: { center: [-5.7, 7.6], radius: [1.1, 0.6] },
    focalLength: 13,
  }) },
  // Bedroom A: the biggest bedroom
  { id: 'bedroom-a', label: 'Bedroom A', floor: 'Second floor', shot: roomSweep('Bedroom A', {
    floor: F2, bounds: [-10.85, -7.3, 0.2, 3.75],
    door: [[-7.5, 4.6], [-7.5, 3.3]],
  }) },
  // Bedroom B: beside the stairs
  { id: 'bedroom-b', label: 'Bedroom B', floor: 'Second floor', shot: roomSweep('Bedroom B', {
    floor: F2, bounds: [-10.85, -7.3, 6.1, 8.75],
    door: [[-7.45, 5.2], [-7.45, 6.5]], eye: { radius: [1.35, 0.9] }, focalLength: 14,
  }) },
  // Bedroom C: between Bedroom A and the bathroom
  { id: 'bedroom-c', label: 'Bedroom C', floor: 'Second floor', shot: roomSweep('Bedroom C', {
    floor: F2, bounds: [-7.15, -4.15, 0.2, 3.65],
    door: [[-6.35, 4.6], [-6.35, 3.2]], eye: { radius: [1.1, 1.3] }, focalLength: 14,
  }) },
];
