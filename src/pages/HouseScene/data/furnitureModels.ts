import type { ThreeModel } from '../../../types';

// Screen centre in world coordinates, including its offset in the TV cabinet.
function tvChair(name: string, x: number, z: number): ThreeModel {
  return {
    name,
    model: '/3dmodels/dining/chair.glb',
    position: [x, 0.6, z],
    rotation: [0, Math.atan2(-10.5 - x, 3.7035 - z), 0],
  };
}

export const furnitureModels: ThreeModel[] = [
  {
    // tools/furniture/entry_shoes.py uses the centre of the 168 cm radiator wall.
    name: 'entranceShoeCabinet',
    model: '/3dmodels/entry-shoes.glb',
    position: [-4.99, 0.6, 4.1],
    collisionBoxes: [
      { position: [.43, .68, .136], args: [.72, 1.36, .27] },
    ],
  },
  {
    name: 'entrance',
    // Left when entering. Back at z=5.90, pulls flush with the door reveal at 5.30.
    model: '/3dmodels/entry-wardrobe.glb',
    position: [-4.99, 0.6, 5.9],
    rotation: [0, Math.PI, 0],
    collisionBoxes: [
      { position: [-.42, .24, .285], args: [.84, .48, .57] },
      { position: [.42, 1.4, .284], args: [.84, 2.8, .568] },
    ],
  },
  {
    // From ref/Models/kitchen/Kitchen - revised.blend (tools/furniture/kitchen.py).
    // Same CAD assembly and origin as the old kitchen.glb, so same placement.
    name: 'kitchen',
    model: '/3dmodels/kitchen-revised.glb',
    surfaces: { 'Warm greige lacquer': 'kitchenBeige' },
    // Local centres and dimensions in metres. The fridge starts at vertex
    // 78,284 in the CAD mesh, beyond Cannon's signed 16-bit triangle indices.
    collisionBoxes: [
      { position: [1.428, .95, .625], args: [.704, 1.9, .7] }, // fridge
      { position: [-1.175, 1.2, -.94], args: [1.25, 2.4, .62] }, // tall bank
      { position: [.625, .45, -.94], args: [2.35, .9, .62] }, // hob
      { position: [1.49, .45, -.19], args: [.62, .9, .88] }, // sink
    ],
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
    // Authored in sectional coordinates, including the terrace blind and dining vase.
    name: 'livingAccents',
    model: '/3dmodels/living/accents.glb',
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
    // Dining set 120x75 - tucked.blend, exported with export_furniture.py.
    // One chair per side. Keep the west edge at x = -7.8 beside the TV chairs.
    name: 'diningSet',
    model: '/3dmodels/living/dining-set.glb',
    position: [-6.985, 0.6, 1.6],
    rotation: [0, 0, 0],
  },
  tvChair('livingTvChairWest', -8.5, 0.8),
  // Guest room, centred on the 275 cm wall between x -10.85 and -8.10.
  // The wall has a recess for the existing switch. Move bed and bedding together.
  ...['wall', 'bed', 'bedding'].map((part): ThreeModel => ({
    name: `guestBedroom-${part}`,
    model: `/3dmodels/guest/${part}.glb`,
    position: [-9.475, 0.6, 6.15],
    rotation: [0, 0, 0],
  })),
  {
    // Left on entry, 2 cm off the window wall. The pulls face the bed.
    name: 'guestBedroom-closet',
    model: '/3dmodels/guest/closet.glb',
    position: [-7.102, 0.6, 8.03],
    rotation: [0, -Math.PI / 2, 0],
    collisionBoxes: [
      { position: [0, 1.2, .30], args: [1.6, 2.4, .60] },
    ],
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
    name: 'utilityToiletCabinet',
    model: '/3dmodels/toilet-cabinet.glb',
    position: [-5.27, 1.6, 6.021],
    rotation: [0, 0, 0],
  },
  {
    name: 'utilityLaundryTower',
    model: '/3dmodels/laundry-tower.glb',
    position: [-4.151, 0.6, 8.51],
    rotation: [0, -Math.PI / 2, 0],
  },
  {
    // West wall. The origin is the countertop's back centre, 88 cm above
    // the floor. Left edge sits 50 cm from the window wall (z = 8.85).
    name: 'utilityVanity',
    model: '/3dmodels/utility-vanity.glb',
    position: [-6.979, 1.48, 7.745],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    name: 'utilityShower',
    model: '/3dmodels/rain-shower.glb',
    position: [-4.47, 1.62, 8.019],
    rotation: [0, Math.PI, 0],
  },
  {
    name: 'bathroomShower',
    model: '/3dmodels/rain-shower-chrome.glb',
    position: [-5.699, 4.62, 6.17],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    name: 'bathroom-f2',
    model: '/3dmodels/bathroom-f2.glb',
    position: [-4.925, 3.6, 5.32],
    rotation: [0, Math.PI / 2, 0],
  },
  {
    // Back centre of the 80 cm top, aligned with the existing mirror.
    name: 'bathroomVanity',
    model: '/3dmodels/bathroom-vanity.glb',
    position: [-4.151, 4.48, 4.52],
    rotation: [0, -Math.PI / 2, 0],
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
