import { useEffect, useRef, useState } from 'react';
import {
  Map as LibreMap,
  Marker,
  NavigationControl,
  setWorkerUrl,
  type GeoJSONSource,
} from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';
import { Crosshair, Layers3, ChevronDown } from 'lucide-react';
import { places, type Point } from '../types';
import type { Camera } from '../editor';
import { captureCamera, cameraOptions } from '../camera';
import {
  spatialLayers,
  type SpatialLayerData,
  type SpatialLayerId,
} from './mapLayers';

setWorkerUrl(workerUrl);

type Props = {
  theme: 'dark' | 'light';
  target: Point & { revision: number };
  point?: Point | null;
  radius?: number;
  showRadius?: boolean;
  onPick?: (point: Point) => void;
  layers?: SpatialLayerData;
};

const noLayers: SpatialLayerData = {};

function syncSpatialLayers(
  map: LibreMap,
  data: SpatialLayerData,
  hidden: Set<SpatialLayerId>,
) {
  for (const layer of spatialLayers) {
    const sourceId = `blasa-${layer.id}`;
    const sourceData = data[layer.id];
    const source = map.getSource(sourceId) as GeoJSONSource | undefined;
    if (!sourceData) {
      if (map.getLayer(sourceId)) map.removeLayer(sourceId);
      if (source) map.removeSource(sourceId);
      continue;
    }
    if (source) source.setData(sourceData);
    else map.addSource(sourceId, { type: 'geojson', data: sourceData });
    if (!map.getLayer(sourceId)) {
      if (layer.kind === 'circle')
        map.addLayer({
          id: sourceId,
          type: 'circle',
          source: sourceId,
          paint: {
            'circle-color': layer.color,
            'circle-radius': 5,
            'circle-stroke-width': 1,
            'circle-stroke-color': '#111C2D',
          },
        });
      else if (layer.kind === 'fill')
        map.addLayer({
          id: sourceId,
          type: 'fill',
          source: sourceId,
          paint: { 'fill-color': layer.color, 'fill-opacity': 0.15 },
        });
      else
        map.addLayer({
          id: sourceId,
          type: 'heatmap',
          source: sourceId,
          paint: {
            'heatmap-color': [
              'interpolate',
              ['linear'],
              ['heatmap-density'],
              0,
              'rgba(70,214,176,0)',
              1,
              layer.color,
            ],
          },
        });
    }
    map.setLayoutProperty(
      sourceId,
      'visibility',
      hidden.has(layer.id) ? 'none' : 'visible',
    );
  }
}

function radiusPolygon(point: Point, meters: number) {
  const ring: number[][] = [];
  const latitude = (point.lat * Math.PI) / 180;
  const longitude = (point.lng * Math.PI) / 180;
  const distance = meters / 6371000;
  for (let i = 0; i <= 64; i++) {
    const bearing = (i / 64) * 2 * Math.PI;
    const lat = Math.asin(
      Math.sin(latitude) * Math.cos(distance) +
        Math.cos(latitude) * Math.sin(distance) * Math.cos(bearing),
    );
    const lng =
      longitude +
      Math.atan2(
        Math.sin(bearing) * Math.sin(distance) * Math.cos(latitude),
        Math.cos(distance) - Math.sin(latitude) * Math.sin(lat),
      );
    ring.push([(lng * 180) / Math.PI, (lat * 180) / Math.PI]);
  }
  return {
    type: 'Feature' as const,
    properties: {},
    geometry: { type: 'Polygon' as const, coordinates: [ring] },
  };
}

export default function MapView({
  theme,
  target,
  point,
  radius = 500,
  showRadius = true,
  onPick,
  layers = noLayers,
}: Props) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<LibreMap | null>(null);
  const marker = useRef<Marker | null>(null);
  const camera = useRef<Camera | null>(null);
  const pickRef = useRef(onPick);
  const pointRef = useRef(point);
  const radiusRef = useRef(radius);
  const showRadiusRef = useRef(showRadius);
  const [layersOpen, setLayersOpen] = useState(() => window.innerWidth > 760);
  const [hiddenLayers, setHiddenLayers] = useState<Set<SpatialLayerId>>(
    () => new Set(),
  );
  const layersRef = useRef(layers);
  const hiddenRef = useRef(hiddenLayers);
  layersRef.current = layers;
  hiddenRef.current = hiddenLayers;
  const [zoom, setZoom] = useState(13);
  const [failed, setFailed] = useState(false);
  const [warning, setWarning] = useState(false);
  const [attempt, setAttempt] = useState(0);
  pickRef.current = onPick;
  pointRef.current = point;
  radiusRef.current = radius;
  showRadiusRef.current = showRadius;

  function updateRadius() {
    const current = map.current;
    const source = current?.getSource('candidate-radius') as
      GeoJSONSource | undefined;
    if (source) {
      source.setData(
        pointRef.current && showRadiusRef.current
          ? radiusPolygon(pointRef.current, radiusRef.current)
          : { type: 'FeatureCollection', features: [] },
      );
    }
  }

  useEffect(() => {
    if (!container.current) return;
    let instance: LibreMap;
    try {
      instance = new LibreMap({
        container: container.current,
        style: `https://tiles.openfreemap.org/styles/${theme === 'dark' ? 'dark' : 'liberty'}`,
        ...cameraOptions(camera.current, target),
      });
    } catch {
      setFailed(true);
      return;
    }
    map.current = instance;
    setFailed(false);
    setWarning(false);
    let loaded = false;
    const timeout = window.setTimeout(() => {
      if (!loaded) setFailed(true);
    }, 15000);
    instance.on('load', () => {
      loaded = true;
      window.clearTimeout(timeout);
      setFailed(false);
      setWarning(false);
    });
    instance.on('error', () => {
      if (!loaded) setFailed(true);
      else setWarning(true);
    });
    instance.on('idle', () => {
      if (loaded && instance.areTilesLoaded()) setWarning(false);
    });
    instance.addControl(
      new NavigationControl({ showCompass: false }),
      'top-right',
    );
    instance.on('style.load', () => {
      if (theme === 'dark') {
        for (const layer of instance.getStyle().layers) {
          if (layer.id === 'background') {
            instance.setPaintProperty(layer.id, 'background-color', '#142331');
          } else if (layer.type === 'fill' && layer.id === 'water') {
            instance.setPaintProperty(layer.id, 'fill-color', '#0b1522');
          } else if (
            layer.type === 'fill' &&
            /landuse|landcover|building/.test(layer.id)
          ) {
            instance.setPaintProperty(layer.id, 'fill-color', '#192c3a');
          } else if (
            layer.type === 'line' &&
            /highway|railway/.test(layer.id)
          ) {
            instance.setPaintProperty(
              layer.id,
              'line-color',
              /major|motorway/.test(layer.id) ? '#40566c' : '#2c4155',
            );
          } else if (
            layer.type === 'symbol' &&
            /place_|water_name|highway_name/.test(layer.id)
          ) {
            instance.setPaintProperty(layer.id, 'text-color', '#b8c8d9');
            instance.setPaintProperty(layer.id, 'text-halo-color', '#111c2d');
          }
        }
      }
      syncSpatialLayers(instance, layersRef.current, hiddenRef.current);
      instance.addSource('candidate-radius', {
        type: 'geojson',
        data: { type: 'FeatureCollection', features: [] },
      });
      instance.addLayer({
        id: 'candidate-fill',
        type: 'fill',
        source: 'candidate-radius',
        paint: { 'fill-color': '#46D6B0', 'fill-opacity': 0.22 },
      });
      instance.addLayer({
        id: 'candidate-line',
        type: 'line',
        source: 'candidate-radius',
        paint: { 'line-color': '#46D6B0', 'line-width': 2 },
      });
      updateRadius();
    });
    instance.on('click', (event) =>
      pickRef.current?.({ lng: event.lngLat.lng, lat: event.lngLat.lat }),
    );
    instance.on('zoom', () => setZoom(instance.getZoom()));
    const observer = new ResizeObserver(() => instance.resize());
    observer.observe(container.current);
    return () => {
      window.clearTimeout(timeout);
      camera.current = captureCamera(instance);
      observer.disconnect();
      marker.current?.remove();
      marker.current = null;
      instance.remove();
      map.current = null;
    };
    // The map is recreated only when the basemap theme changes.
  }, [theme, attempt]);

  useEffect(() => {
    const current = map.current;
    if (current?.isStyleLoaded())
      syncSpatialLayers(current, layers, hiddenLayers);
  }, [layers, hiddenLayers]);

  useEffect(() => {
    const media = window.matchMedia('(max-width: 760px)');
    const onChange = () => setLayersOpen(!media.matches);
    media.addEventListener('change', onChange);
    return () => media.removeEventListener('change', onChange);
  }, []);

  useEffect(() => {
    map.current?.flyTo({ center: [target.lng, target.lat], essential: true });
  }, [target]);

  useEffect(() => {
    marker.current?.remove();
    marker.current = null;
    if (point && map.current) {
      marker.current = new Marker({ color: '#46D6B0' })
        .setLngLat([point.lng, point.lat])
        .addTo(map.current);
    }
    updateRadius();
  }, [point, radius, theme, attempt, showRadius]);

  return (
    <div className="map-view">
      <div
        className="map-canvas"
        ref={container}
        aria-label="Interactive map of Casablanca"
      />
      {(failed || warning) && (
        <div className={failed ? 'map-failure' : 'map-warning'} role="status">
          <span>
            {failed
              ? 'Map could not load. Check your connection and WebGL support.'
              : 'Some map data could not load.'}
          </span>
          <button
            className="secondary-button"
            onClick={() => setAttempt((old) => old + 1)}
          >
            Retry map
          </button>
        </div>
      )}
      <div className="layer-control">
        <button
          className="layer-heading"
          onClick={() => setLayersOpen(!layersOpen)}
          aria-expanded={layersOpen}
        >
          <Layers3 size={16} /> <span>Map layers</span>{' '}
          <ChevronDown size={15} />
        </button>
        {layersOpen && (
          <div className="layer-list">
            <div className="layer-item">
              <span className="layer-check">✓</span> Geographic basemap
            </div>
            {spatialLayers.map((layer) => (
              <label className="layer-item muted-layer" key={layer.id}>
                <input
                  type="checkbox"
                  disabled={!layers[layer.id]}
                  checked={!!layers[layer.id] && !hiddenLayers.has(layer.id)}
                  onChange={() =>
                    setHiddenLayers((old) => {
                      const next = new Set(old);
                      if (next.has(layer.id)) next.delete(layer.id);
                      else next.add(layer.id);
                      return next;
                    })
                  }
                />
                {layer.label}
              </label>
            ))}
            <div className="layer-note">
              Spatial layers are not connected; OSM candidates are not shown.
            </div>
          </div>
        )}
      </div>
      <button
        className="map-reset"
        title="Return to Casablanca"
        aria-label="Return to Casablanca"
        onClick={() =>
          map.current?.flyTo({
            center: [places[0].lng, places[0].lat],
            zoom: 13,
          })
        }
      >
        <Crosshair size={18} />
      </button>
      <div className="map-caption">
        {zoom < 11 ? 'City overview' : 'Street view'} · OpenFreeMap
      </div>
      {onPick && (
        <div className="map-instruction">
          Click the map to place a candidate
        </div>
      )}
    </div>
  );
}
