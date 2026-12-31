import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { performance } from 'node:perf_hooks';
import { deserialize } from 'flatgeobuf/geojson';
import GeoJSONReader from 'jsts/org/locationtech/jts/io/GeoJSONReader.js';
import GeometryFactory from 'jsts/org/locationtech/jts/geom/GeometryFactory.js';
import DistanceOp from 'jsts/org/locationtech/jts/operation/distance/DistanceOp.js';
import BufferOp from 'jsts/org/locationtech/jts/operation/buffer/BufferOp.js';
import OverlayOp from 'jsts/org/locationtech/jts/operation/overlay/OverlayOp.js';
import proj4 from 'proj4';

export const SPATIAL_LAYERS = [
  'cafes',
  'education',
  'offices-commercial',
  'transport',
  'roads',
] as const;
export type SpatialLayerName = (typeof SPATIAL_LAYERS)[number];
export const SOURCE_CRS = 'EPSG:4326';
export const ANALYSIS_CRS = 'EPSG:32629';
proj4.defs(
  ANALYSIS_CRS,
  '+proj=utm +zone=29 +datum=WGS84 +units=m +no_defs +type=crs',
);

export interface SpatialFeature {
  type: 'Feature';
  geometry: Record<string, unknown>;
  properties: {
    osm_type: string;
    osm_id: number;
    category_json: string;
    source_properties_json: string;
  };
}

export interface LayerManifest {
  file: string;
  sha256: string;
  sizeBytes: number;
  featureCount: number;
  categories: string[];
  geometryTypeCounts: Record<string, number>;
  analysisBounds: [number, number, number, number];
  source: {
    name: string;
    relativePath: string;
    sha256: string | null;
    snapshotTimestampUtc: string;
    featureCount: number;
    validGeometryCount: number;
    exclusionCounts: Record<string, number>;
    malformedRecordCount: number;
    availabilityStatus: string;
    sourceCrs: string;
    license: string;
    attribution: string;
  };
}

export interface SpatialArtifactManifest {
  artifactSchemaVersion: '2';
  datasetVersion: string;
  analysisCrs: string;
  coverageNote: string;
  layers: Record<SpatialLayerName, LayerManifest>;
}

export interface SpatialLayerResult {
  layer: SpatialLayerName;
  datasetVersion: string;
  availability: 'available' | 'available_with_exclusions';
  sourceFeatureCount: number;
  sourceUsableGeometryCount: number;
  sourceExclusionCounts: Record<string, number>;
  sourceSha256: string | null;
  sourceSnapshotTimestampUtc: string;
  bboxCandidateCount: number;
  indexSearchRadiusM: number;
  includedFeatureCountsWithinRadius: Record<string, number>;
  nearestMByCategory?: Record<string, number>;
  mappedLineLengthWithinRadiusM?: number;
  unsupportedForRoadLengthCount?: number;
  coverageNote: string;
  interpretation: string;
}

const geometryReader = new GeoJSONReader(new GeometryFactory());

function projectCandidate(
  longitude: number,
  latitude: number,
): [number, number] {
  if (!Number.isFinite(longitude) || longitude < -180 || longitude > 180) {
    throw new RangeError('longitude is outside EPSG:4326 limits');
  }
  if (!Number.isFinite(latitude) || latitude < -90 || latitude > 90) {
    throw new RangeError('latitude is outside EPSG:4326 limits');
  }
  const point = proj4(SOURCE_CRS, ANALYSIS_CRS, [longitude, latitude]);
  if (!Number.isFinite(point[0]) || !Number.isFinite(point[1])) {
    throw new RangeError('candidate projection failed');
  }
  return [point[0], point[1]];
}

function validateFeature(feature: SpatialFeature): void {
  if (
    !feature.geometry ||
    !feature.properties ||
    typeof feature.properties.osm_type !== 'string' ||
    !Number.isSafeInteger(feature.properties.osm_id) ||
    typeof feature.properties.category_json !== 'string' ||
    typeof feature.properties.source_properties_json !== 'string'
  ) {
    throw new Error('artifact feature is malformed');
  }
  const source = JSON.parse(
    feature.properties.source_properties_json,
  ) as Record<string, unknown>;
  const category = JSON.parse(feature.properties.category_json) as unknown;
  if (
    source.osm_type !== feature.properties.osm_type ||
    source.osm_id !== feature.properties.osm_id ||
    typeof category !== 'string' ||
    source.category !== category
  ) {
    throw new Error('artifact OSM identity mismatch');
  }
}

function sortedCounts(counts: Record<string, number>): Record<string, number> {
  return Object.fromEntries(
    Object.entries(counts).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)),
  );
}

export function analyzeSpatialFeatures(
  layer: SpatialLayerName,
  features: SpatialFeature[],
  longitude: number,
  latitude: number,
  radiusM: number,
  manifest: SpatialArtifactManifest,
  indexSearchRadiusM = radiusM,
): SpatialLayerResult {
  if (!Number.isFinite(radiusM) || radiusM <= 0 || radiusM > 5000) {
    throw new RangeError('radiusM must be in (0, 5000]');
  }
  if (manifest.analysisCrs !== ANALYSIS_CRS) {
    throw new Error('artifact CRS metadata is not supported');
  }
  const [x, y] = projectCandidate(longitude, latitude);
  const candidate = geometryReader.read({ type: 'Point', coordinates: [x, y] });
  const included: Record<string, number> = {};
  const nearest: Record<string, number> = {};
  let roadLength = 0;
  const roadBuffer =
    // Shapely's default Point.buffer uses 16 segments per quadrant.
    layer === 'roads' ? BufferOp.bufferOp(candidate, radiusM, 16) : undefined;

  for (const feature of features) {
    validateFeature(feature);
    const geom = geometryReader.read(feature.geometry);
    const category =
      (JSON.parse(feature.properties.category_json) as string) ||
      'uncategorized';
    if (layer === 'roads') {
      if (
        geom.getGeometryType() !== 'LineString' &&
        geom.getGeometryType() !== 'MultiLineString'
      ) {
        continue;
      }
      const clipped = OverlayOp.intersection(geom, roadBuffer);
      if (!clipped.isEmpty()) {
        roadLength += clipped.getLength();
        included[category] = (included[category] ?? 0) + 1;
      }
      continue;
    }

    const distance = DistanceOp.distance(candidate, geom);
    nearest[category] = Math.min(
      nearest[category] ?? Number.POSITIVE_INFINITY,
      distance,
    );
    if (distance <= radiusM) included[category] = (included[category] ?? 0) + 1;
  }

  const layerManifest = manifest.layers[layer];
  const hasExclusions =
    layerManifest.source.malformedRecordCount > 0 ||
    Object.values(layerManifest.source.exclusionCounts).some(
      (count) => count > 0,
    );
  return {
    layer,
    datasetVersion: manifest.datasetVersion,
    availability: hasExclusions ? 'available_with_exclusions' : 'available',
    sourceFeatureCount: layerManifest.source.featureCount,
    sourceUsableGeometryCount: layerManifest.featureCount,
    sourceExclusionCounts: { ...layerManifest.source.exclusionCounts },
    sourceSha256: layerManifest.source.sha256,
    sourceSnapshotTimestampUtc: layerManifest.source.snapshotTimestampUtc,
    bboxCandidateCount: features.length,
    indexSearchRadiusM,
    includedFeatureCountsWithinRadius: sortedCounts(included),
    ...(layer === 'roads'
      ? {
          mappedLineLengthWithinRadiusM: Math.round(roadLength * 100) / 100,
          unsupportedForRoadLengthCount: Object.entries(
            layerManifest.geometryTypeCounts,
          )
            .filter(
              ([type]) => type !== 'LineString' && type !== 'MultiLineString',
            )
            .reduce((total, [, count]) => total + count, 0),
        }
      : {
          nearestMByCategory: Object.fromEntries(
            Object.entries(nearest)
              .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
              .map(([category, distance]) => [
                category,
                Math.round(distance * 100) / 100,
              ]),
          ),
        }),
    coverageNote: manifest.coverageNote,
    interpretation:
      layer === 'roads'
        ? 'Mapped OSM line length only; not pedestrian accessibility, routability, footfall, demand, or a complete street inventory.'
        : 'Counts and nearest distances describe mapped OSM representations, not verified businesses or demand.',
  };
}

export class SpatialFlatGeobufSet {
  readonly loadMs: number;
  readonly manifest: SpatialArtifactManifest;
  private readonly bytes: Map<SpatialLayerName, Buffer>;
  private constructor(
    manifest: SpatialArtifactManifest,
    bytes: Map<SpatialLayerName, Buffer>,
    loadMs: number,
  ) {
    this.manifest = manifest;
    this.bytes = bytes;
    this.loadMs = loadMs;
  }

  static async load(artifactDir: string): Promise<SpatialFlatGeobufSet> {
    const started = performance.now();
    const manifest = JSON.parse(
      await readFile(resolve(artifactDir, 'manifest.json'), 'utf8'),
    ) as SpatialArtifactManifest;
    if (
      manifest.artifactSchemaVersion !== '2' ||
      typeof manifest.datasetVersion !== 'string' ||
      manifest.analysisCrs !== ANALYSIS_CRS ||
      typeof manifest.coverageNote !== 'string' ||
      !SPATIAL_LAYERS.every((name) => Boolean(manifest.layers?.[name])) ||
      Object.keys(manifest.layers ?? {})
        .sort()
        .join(',') !== [...SPATIAL_LAYERS].sort().join(',')
    ) {
      throw new Error('spatial artifact manifest is unsupported');
    }
    const bytes = new Map<SpatialLayerName, Buffer>();
    for (const layer of SPATIAL_LAYERS) {
      const item = manifest.layers[layer];
      if (!item || !item.source || typeof item.source !== 'object') {
        throw new Error('spatial layer manifest is unsupported');
      }
      if (
        item.file !== `${layer}.fgb` ||
        !/^[0-9a-f]{64}$/.test(item.sha256) ||
        !/^[0-9a-f]{64}$/.test(item.source.sha256 ?? '') ||
        item.source.sourceCrs !== SOURCE_CRS ||
        item.featureCount !== item.source.validGeometryCount ||
        !Number.isSafeInteger(item.featureCount) ||
        item.featureCount < 1 ||
        !Number.isSafeInteger(item.source.featureCount) ||
        item.source.featureCount < item.featureCount ||
        !Array.isArray(item.categories) ||
        item.categories.length === 0 ||
        item.categories.some((category) => typeof category !== 'string') ||
        new Set(item.categories).size !== item.categories.length ||
        !Array.isArray(item.analysisBounds) ||
        item.analysisBounds.length !== 4 ||
        !item.analysisBounds.every(Number.isFinite) ||
        item.analysisBounds[0] > item.analysisBounds[2] ||
        item.analysisBounds[1] > item.analysisBounds[3]
      ) {
        throw new Error('spatial layer manifest is unsupported');
      }
      const content = await readFile(resolve(artifactDir, item.file));
      const checksum = createHash('sha256').update(content).digest('hex');
      if (checksum !== item.sha256 || content.byteLength !== item.sizeBytes) {
        throw new Error('spatial artifact checksum or size mismatch');
      }
      bytes.set(layer, content);
    }
    return new SpatialFlatGeobufSet(
      manifest,
      bytes,
      performance.now() - started,
    );
  }

  async query(
    layer: SpatialLayerName,
    longitude: number,
    latitude: number,
    radiusM: number,
  ): Promise<SpatialLayerResult> {
    if (!this.bytes.has(layer))
      throw new Error('requested layer is unavailable');
    const [x, y] = projectCandidate(longitude, latitude);
    const bounds = this.manifest.layers[layer].analysisBounds;
    const maxSearch =
      Math.max(
        Math.abs(x - bounds[0]),
        Math.abs(x - bounds[2]),
        Math.abs(y - bounds[1]),
        Math.abs(y - bounds[3]),
      ) + 1;
    const buffer = this.bytes.get(layer)!;
    let searchRadius = Math.min(radiusM, maxSearch);
    let result: SpatialLayerResult | undefined;
    for (let attempt = 0; attempt < 32; attempt += 1) {
      const selected: SpatialFeature[] = [];
      for await (const feature of deserialize(buffer, {
        rect: {
          minX: x - searchRadius,
          minY: y - searchRadius,
          maxX: x + searchRadius,
          maxY: y + searchRadius,
        },
      })) {
        selected.push(feature as unknown as SpatialFeature);
      }
      result = analyzeSpatialFeatures(
        layer,
        selected,
        longitude,
        latitude,
        radiusM,
        this.manifest,
        searchRadius,
      );
      if (layer === 'roads') break;
      const categories = this.manifest.layers[layer].categories;
      const nearest = result.nearestMByCategory ?? {};
      const allCategoriesBounded =
        categories.length > 0 &&
        categories.every((category) => {
          const distance = nearest[category];
          return distance !== undefined && distance + 0.005 <= searchRadius;
        });
      const coversBounds =
        x - searchRadius <= bounds[0] &&
        y - searchRadius <= bounds[1] &&
        x + searchRadius >= bounds[2] &&
        y + searchRadius >= bounds[3];
      if (
        allCategoriesBounded ||
        coversBounds ||
        searchRadius >= maxSearch ||
        categories.length === 0
      )
        break;
      // A full-extent query avoids repeatedly re-reading the same artifact for
      // layers with several categories whose global nearest values are needed.
      searchRadius =
        categories.length > 1
          ? maxSearch
          : Math.min(maxSearch, searchRadius * 2);
    }
    if (!result) throw new Error('spatial index query was inconclusive');
    return result;
  }
}
