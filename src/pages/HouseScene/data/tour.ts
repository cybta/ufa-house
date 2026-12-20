import { CatmullRomCurve3, Vector3 } from 'three';

export const recordingSize = { width: 1920, height: 1080 };

type Point = [number, number, number];

// A camera move: where the camera is and what it looks at, for t from 0 to 1.
export interface Shot {
  name: string;
  seconds: number;
  focalLength?: number; // mm; wider (smaller) for tight rooms. Default 18
  pose: (t: number, eye: Vector3, focus: Vector3) => void;
}

// Each shot has its own dolly and focal path. Cut between disconnected spaces.
function shot(name: string, seconds: number, path: Point[], focus: Point[]): Shot {
  const curve = (points: Point[]) =>
    new CatmullRomCurve3(points.map(p => new Vector3(...p)));
  const eyeCurve = curve(path), focusCurve = curve(focus);
  return {
    name, seconds,
    pose: (t, eye, target) => {
      // Ease into each tracking shot without stopping in the middle of a room.
      const u = t - 0.2 * Math.sin(2 * Math.PI * t) / (2 * Math.PI);
      eyeCurve.getPointAt(u, eye);
      focusCurve.getPointAt(u, target);
    },
  };
}

const shots = {
  arrival: shot('Arrival', 13,
    [[4.5,5.6,10], [2,3.8,6.1], [-1,2.4,4.85], [-3.6,2.14,4.84],
     [-5.5,2.1,4.83], [-7.19,2.09,4.68], [-7.26,2.04,3.36]],
    [[-6,3,4.7], [-5,2,4.8], [-6.4,1.9,4.85], [-8.7,1.85,4.8],
     [-8.4,1.8,4.5], [-7.3,1.8,3.5], [-7.2,1.55,1.6]]),
  living: shot('Living and dining', 9,
    [[-6.82,2.07,3.26], [-7.83,2,2.53], [-8.08,1.91,1.69], [-7.97,1.95,.72]],
    [[-9.85,1.69,1.1], [-10.2,1.75,1.65], [-10,1.68,2.53], [-9.55,1.76,3.58]]),
  kitchen: shot('Kitchen', 8,
    [[-7.63,2.04,.55], [-6.33,2.06,.64], [-5.7,1.97,1.36], [-5.7,1.94,1.94]],
    [[-4.45,1.86,1.4], [-4.6,1.77,2.14], [-4.87,1.69,3.1], [-5.7,1.67,3.55]]),
  guest: shot('Guest bedroom', 6,
    [[-7.64,2.06,5.61], [-7.68,2.04,6.28], [-7.97,2,6.88],
     [-8.02,1.91,7.88], [-8.04,1.9,8.48]],
    [[-7.72,1.83,7.5], [-8.82,1.65,7.58], [-9.52,1.5,7.1], [-9.62,1.64,6.66]]),
  utility: shot('Utility and shower', 6,
    [[-6.44,2.02,5.62], [-6.44,2,6.53], [-5.98,1.96,7.2], [-5.56,1.98,7.52]],
    [[-6.41,1.8,7.45], [-6.53,1.57,7.96], [-5.43,1.55,8.56], [-4.38,1.77,8.16]]),
  staircase: shot('Staircase', 9,
    [[-7.43,2.04,4.56], [-8.5,2.05,4.55], [-10.21,3.25,4.54],
     [-10.38,3.32,5.42], [-9.31,3.85,5.47], [-8.03,5,5.47], [-7.29,5.07,5.38]],
    [[-10.68,2.76,4.53], [-10.71,3.04,4.57], [-10.59,3.2,5.42],
     [-9.12,3.87,5.49], [-7.66,4.86,5.49], [-6.57,5,5.42], [-6.36,4.89,4.78]]),
  // Bedroom B: the small bedroom beside the stairs.
  bedroomB: shot('Bedroom B', 6,
    [[-7.47,5.06,5.57], [-7.47,5.02,6.65], [-7.54,4.93,7.72], [-7.67,4.89,8.46]],
    [[-7.54,4.81,7.48], [-8.68,4.58,7.78], [-9.76,4.43,7.5], [-10,4.49,7.17]]),
  office: shot('Office', 6,
    [[-6.36,5.03,5.72], [-6.36,4.99,6.89], [-6.43,4.88,7.67], [-6.44,4.86,8.45]],
    [[-6.36,4.79,7.54], [-5.04,4.56,7.98], [-4.24,4.59,7.91], [-4.37,4.56,7.35]]),
  bathroom: shot('Upstairs bathroom', 6,
    [[-6.34,5.04,4.62], [-5.62,4.99,4.62], [-5.18,4.94,4.78], [-4.93,4.92,5.32]],
    [[-4.21,4.79,4.54], [-4.21,4.73,4.55], [-4.26,4.56,5.68], [-5.33,4.71,6.38]]),
  // Bedroom C: between Bedroom A and the bathroom.
  bedroomC: shot('Bedroom C', 6,
    [[-6.35,5.04,4.43], [-6.35,4.97,3.33], [-6.44,4.9,1.96], [-6.35,4.89,.71]],
    [[-6.34,4.78,2.5], [-5.36,4.53,1.91], [-4.65,4.43,2.37], [-4.9,4.51,2.91]]),
  // Bedroom A: the biggest bedroom.
  bedroomA: shot('Bedroom A', 7,
    [[-7.48,5.1,4.39], [-7.48,5,3.22], [-7.49,4.9,1.82], [-7.65,4.87,.64]],
    [[-7.55,4.8,2.63], [-8.85,4.55,1.78], [-9.83,4.46,1.75], [-9.98,4.66,1.96]]),
  garden: shot('Garden elevation', 7,
    [[-9.1,2.29,-1.7], [-8.45,3.2,-4.4], [-6.9,4.08,-7.3], [-4.6,5.3,-9.6]],
    [[-9,1.8,.5], [-8,2.3,.6], [-7.5,2.93,1], [-7.5,3,1.3]]),
};

export const tour = [
  shots.arrival, shots.living, shots.kitchen, shots.guest, shots.utility, shots.staircase,
  shots.bedroomB, shots.office, shots.bathroom, shots.bedroomC, shots.bedroomA, shots.garden,
];

export const secondsOf = (list: Shot[]) => list.reduce((sum, s) => sum + s.seconds, 0);

export const tourSeconds = secondsOf(tour);
