// Finishes offered in the wall menu ([E] while looking at a wall).
//
// Paint: just a colour. Textured finishes: put the images in
// public/textures/walls/ and give the real size of one image in metres
// (sizeM), so it keeps its true scale on every wall.
export interface WallFinish {
  id: string;
  name: string;
  color?: string; // paint colour, or a tint over the texture
  roughness?: number; // 0 glossy .. 1 matte
  map?: string;
  normalMap?: string;
  roughnessMap?: string;
  sizeM?: [number, number]; // width, height of one texture repeat
}

// Restores the wall's look from the house model
export const ORIGINAL_FINISH = 'original';

export const wallFinishes: WallFinish[] = [
  { id: ORIGINAL_FINISH, name: 'Original' },

  // Wallpapers, named by article number. Made seamless from the product
  // photos in ref/textures/walls by tools/rooms/wall_textures.py.
  // Leaves: half-drop pattern; one strip (450 px) taken as a 53 cm roll,
  // so the tile is 2 strips x 1 repeat = 106 x 64 cm
  {
    id: '61040-03',
    name: '61040-03',
    map: '/textures/walls/61040-03-color.jpg',
    sizeM: [1.06, 0.643],
    roughness: 0.85,
  },
  // Plain woven papers, at the same photo scale (75 cm per tile)
  ...['89410916', '89410917', '89410925', '89466197'].map((article) => ({
    id: article,
    name: article,
    map: `/textures/walls/${article}-color.jpg`,
    normalMap: `/textures/walls/${article}-normal.jpg`,
    sizeM: [0.75, 0.75] as [number, number],
    roughness: 0.88,
  })),

  // Paints
  { id: 'paint-white', name: 'Matte white', color: '#f2f0eb', roughness: 0.92 },
  { id: 'paint-warm-white', name: 'Warm white', color: '#eee4d3', roughness: 0.92 },
  { id: 'paint-greige', name: 'Greige', color: '#c9bcaa', roughness: 0.9 },
  { id: 'paint-sage', name: 'Sage green', color: '#a5b199', roughness: 0.9 },
  { id: 'paint-blue-grey', name: 'Blue grey', color: '#98a6b0', roughness: 0.9 },
  { id: 'paint-terracotta', name: 'Terracotta', color: '#bf7a5b', roughness: 0.9 },
  { id: 'paint-charcoal', name: 'Charcoal', color: '#4b4a48', roughness: 0.88 },
];
