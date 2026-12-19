import * as THREE from 'three';

export interface SurfacePick {
  point: THREE.Vector3;
  // World-space normal of the picked face, pointing towards the viewer
  normal: THREE.Vector3;
}

export interface Measurement {
  // parallel: two walls (or floor and ceiling) facing each other or the same way
  kind: 'parallel' | 'angled';
  // parallel: distance between the two planes. angled: from the first
  // surface's plane to the second point
  distance: number;
  // straight line between the two picked points
  direct: number;
  // angle between the two surfaces (0 = parallel)
  angleDeg: number;
  // where to draw the measured line: on the first plane -> second point
  from: THREE.Vector3;
  to: THREE.Vector3;
}

// Surfaces within this angle of each other count as parallel
const PARALLEL_DEG = 2;

export const measure = (a: SurfacePick, b: SurfacePick): Measurement => {
  const offset = b.point.clone().sub(a.point);
  const along = offset.dot(a.normal);
  const cos = Math.min(1, Math.abs(a.normal.dot(b.normal)));
  const angleDeg = THREE.MathUtils.radToDeg(Math.acos(cos));
  return {
    kind: angleDeg <= PARALLEL_DEG ? 'parallel' : 'angled',
    distance: Math.abs(along),
    direct: offset.length(),
    angleDeg,
    // Foot of the perpendicular from the second point onto the first plane
    from: b.point.clone().addScaledVector(a.normal, -along),
    to: b.point.clone(),
  };
};

export const formatCm = (meters: number) => `${(meters * 100).toFixed(1)} cm`;
