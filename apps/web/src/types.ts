export type Screen =
  'Explore' | 'Evaluate' | 'Compare' | 'Saved' | 'Data & methodology';
export type Point = { lng: number; lat: number };
export type Draft = {
  id: string;
  name: string;
  point: Point;
  radius: number;
  pinned: boolean;
};

// Approximate navigation centers, used only to move the map.
export const places = [
  { name: 'Casablanca', lng: -7.62, lat: 33.59 },
  { name: 'Maârif', lng: -7.632, lat: 33.589 },
  { name: 'Gauthier', lng: -7.629, lat: 33.592 },
  { name: 'Racine', lng: -7.637, lat: 33.585 },
  { name: 'Sidi Belyout', lng: -7.62, lat: 33.597 },
  { name: 'Anfa', lng: -7.65, lat: 33.58 },
];
