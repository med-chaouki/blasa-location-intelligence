import type { GeoJSONSourceSpecification } from 'maplibre-gl';

export const spatialLayers = [
  { id: 'cafes', label: 'Café locations', kind: 'circle', color: '#46D6B0' },
  { id: 'density', label: 'Café density', kind: 'heatmap', color: '#46D6B0' },
  { id: 'restaurants', label: 'Restaurants', kind: 'circle', color: '#5B9BFF' },
  {
    id: 'education',
    label: 'Educational institutions',
    kind: 'circle',
    color: '#F2B85C',
  },
  {
    id: 'offices',
    label: 'Offices & commercial POIs',
    kind: 'circle',
    color: '#5B9BFF',
  },
  {
    id: 'transit',
    label: 'Public transport',
    kind: 'circle',
    color: '#46D6B0',
  },
  {
    id: 'boundaries',
    label: 'Administrative boundaries',
    kind: 'fill',
    color: '#5B9BFF',
  },
] as const;

export type SpatialLayerId = (typeof spatialLayers)[number]['id'];
export type SpatialLayerData = Partial<
  Record<SpatialLayerId, GeoJSONSourceSpecification['data']>
>;
