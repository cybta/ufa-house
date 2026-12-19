import type { ThreeModel } from '../../../types';

export const furnitureModels: ThreeModel[] = [
  {
    name: 'entrance',
    model: '/3dmodels/entrance.glb',
    position: [-4.99, 0.6, 5],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    // From ref/Models/kitchen/Kitchen - revised.blend (tools/furniture/kitchen.py).
    // Same CAD assembly and origin as the old kitchen.glb, so same placement.
    name: 'kitchen',
    model: '/3dmodels/kitchen-revised.glb',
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
    // Dining set: walnut table 160 x 80 cm with 6 chairs (2 per side, 1 at
    // each end), 249 x 165 x 85 cm overall, origin at the centre of its
    // footprint. From ref/Models/table-chairs/Dining set.blend with
    // tools/furniture/export_furniture.py (no scaling). In the open space
    // between kitchen and living room, long side east-west, centred on the
    // tile / wood seam (x -8.45..-5.95, z 0.77..2.43): 1.2 m to the kitchen
    // counter, ~0.85 m to the sofa chaise, and the hall opening (south wall,
    // x -7.84..-6.65) left clear.
    name: 'diningSet',
    model: '/3dmodels/living/dining-set.glb',
    position: [-7.2, 0.6, 1.6],
    rotation: [0, 0, 0],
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
    // Office (F2): x -6.85..-4.15, z 6.65..8.85, floor 3.6. The ceiling
    // slopes down to the east, so the east wall (x -4.15) is the lowest,
    // about 2.0 m.
    //
    // L desk, 153 x 135 x 67 cm, from ref/Models/Office/Desk New - textured.blend
    // (tools/furniture/office_desk.py). Origin at the centre of its footprint;
    // cable trays at local -z, user side and drawer return at local +z / +x.
    // Turned so the user sits facing east with the feature wall in view: top's
    // front edge 1 m off the wall panel, centred on the wall (z 6.985..8.515),
    // return on the north side.
    name: 'officeDesk',
    model: '/3dmodels/office/desk.glb',
    position: [-5.27, 3.6, 7.41],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    // Feature wall (walnut slats, stone panels, 3 lit shelves), 190 x 170 cm,
    // from ref/Models/Office/Back wall - textured.blend
    // (tools/furniture/office_wall.py). Its back is at its origin and it faces
    // local +z, so here it hangs flat on the east (lowest) wall, facing west,
    // centred along it, 15 cm above the floor (15 cm under the ceiling).
    name: 'officeFeatureWall',
    model: '/3dmodels/office/back-wall.glb',
    position: [-4.15, 3.75, 7.75],
    rotation: [0, -Math.PI / 2, 0],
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
