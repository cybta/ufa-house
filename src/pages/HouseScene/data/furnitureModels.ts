import type { ThreeModel } from '../../../types';

export const furnitureModels: ThreeModel[] = [
  {
    name: 'entrance',
    model: '/3dmodels/entrance.glb',
    position: [-4.99, 0.6, 5],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    name: 'kitchen',
    model: '/3dmodels/kitchen.glb',
    position: [-5.4, 0.6, 1.95],
    rotation: [0, -Math.PI / 2, 0],
  },
  {
    // Sectional with chaise, 230 x 153 cm (scaled down from 275 cm on export:
    // tools/furniture/export_furniture.py ... 2.30). Back 3 cm off the living
    // room's west wall (x = wall + 0.03 + 0.42 back depth), facing east;
    // chaise at the north end (towards the windows).
    name: 'livingSofa',
    model: '/3dmodels/living/sectional.glb',
    position: [-10.39, 0.6, 1.50],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    // TV wall unit, 260 x 42 x 280 cm (floor to ceiling). Against the living
    // room's south wall, centred between the west corner (x -10.84) and the
    // hall opening (x -7.84), facing north. Its back is at its origin, so z is
    // the wall (3.75) minus 5 mm. Exported from ref/Models/TV Station with
    // tools/furniture/export_furniture.py
    name: 'livingTvStation',
    model: '/3dmodels/living/tv-station.glb',
    position: [-9.55, 0.6, 3.745],
    rotation: [0, Math.PI, 0],
  },
  {
    name: 'utilityRoom',
    model: '/3dmodels/utility-room.glb',
    // Lines its door up with the house's door opening.
    // Must match "placement" in tools/rooms/build_rooms.py
    position: [-5.535, 0.6, 7.42],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    name: 'bathroom-f2',
    model: '/3dmodels/bathroom-f2.glb',
    position: [-4.925, 3.6, 5.32],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    name: 'Desk',
    model: '/3dmodels/desk.glb',
    position: [-4.95, 3.6, 7],
    rotation: [0, 0, 0],
  },
  {
    name: 'bigBed',
    model: '/3dmodels/big-room/bed.glb',
    position: [-9.7, 3.6, 1.75],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    name: 'second Room bigBed',
    model: '/3dmodels/doubleBed.glb',
    position: [-9.875, 3.6, 7.5],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    name: 'third Room bigBed',
    model: '/3dmodels/doubleBed.glb',
    position: [-4.87, 3.6, 2.77],
    rotation: [0, -Math.PI, 0],
  },
];
