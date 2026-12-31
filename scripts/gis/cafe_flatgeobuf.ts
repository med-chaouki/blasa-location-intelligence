import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { performance } from 'node:perf_hooks';
import { deserialize } from 'flatgeobuf/geojson';
import GeoJSONReader from 'jsts/org/locationtech/jts/io/GeoJSONReader.js';
import GeometryFactory from 'jsts/org/locationtech/jts/geom/GeometryFactory.js';
import DistanceOp from 'jsts/org/locationtech/jts/operation/distance/DistanceOp.js';
import proj4 from 'proj4';

export const SOURCE_CRS = 'EPSG:4326';
export const ANALYSIS_CRS = 'EPSG:32629';
proj4.defs(
  ANALYSIS_CRS,
  '+proj=utm +zone=29 +datum=WGS84 +units=m +no_defs +type=crs',
);

export interface CafeProperties {
  osm_type: string;
  osm_id: number;
  category: string;
  source_properties_json: string;
}

export interface CafeFeature {
  type: 'Feature';
  geometry: Record<string, unknown>;
  properties: CafeProperties;
}

export interface CafeArtifactManifest {
  artifactSchemaVersion: string;
  layer: 'cafes';
  analysisCrs: string;
  coverageNote: string;
  featureCount: number;
  categories: string[];
  analysisBounds: [number, number, number, number];
  source: {
    name: string;
    availabilityStatus: string;
    license: string;
    attribution: string;
    relativePath: string;
    snapshotTimestampUtc: string;
    sha256: string;
    featureCount: number;
    validGeometryCount: number;
    exclusionCounts: Record<string, number>;
    malformedRecordCount: number;
    sourceCrs: string;
  };
  artifact: { file: string; sha256: string; sizeBytes: number };
}

export interface CafeAnalysis {
  candidate: { longitude: number; latitude: number; crs: typeof SOURCE_CRS };
  radiusM: number;
  coverageNote: string;
  sourceLicense: string;
  sourceAttribution: string;
  limitations: string[];
  sourceAvailabilityStatus: string;
  sourceFeatureCount: number;
  sourceUsableGeometryCount: number;
  bboxCandidateCount: number;
  indexSearchRadiusM: number;
  exactFeatureCountsWithinRadius: Record<string, number>;
  exactFeatureCountWithinRadius: number;
  matchedOsmKeys: string[];
  nearestDistanceMByCategory: Record<string, number>;
  score: null;
  provenance: {
    sourceSha256: string;
    sourceSnapshotTimestampUtc: string;
    sourceFeatureCount: number;
    analysisCrs: typeof ANALYSIS_CRS;
  };
}

export interface CafeQueryTimings {
  indexSelectionMs: number;
  exactGeometryMs: number;
}

const geometryReader = new GeoJSONReader(new GeometryFactory());

function projectedCandidate(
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

export function analyzeProjectedCafes(
  features: CafeFeature[],
  candidateLongitude: number,
  candidateLatitude: number,
  radiusM: number,
  provenance: CafeArtifactManifest,
): CafeAnalysis {
  if (!Number.isFinite(radiusM) || radiusM <= 0 || radiusM > 5000) {
    throw new RangeError('radiusM must be in (0, 5000]');
  }
  if (
    provenance.analysisCrs !== ANALYSIS_CRS ||
    provenance.source.sourceCrs !== SOURCE_CRS
  ) {
    throw new Error('artifact CRS metadata is not supported');
  }
  const [x, y] = projectedCandidate(candidateLongitude, candidateLatitude);
  const candidate = geometryReader.read({ type: 'Point', coordinates: [x, y] });
  const nearest: Record<string, number> = {};
  const included: Record<string, number> = {};
  const matches: string[] = [];
  for (const feature of features) {
    if (
      !feature.geometry ||
      !feature.properties ||
      typeof feature.properties.osm_type !== 'string' ||
      !Number.isSafeInteger(feature.properties.osm_id) ||
      typeof feature.properties.category !== 'string' ||
      typeof feature.properties.source_properties_json !== 'string'
    ) {
      throw new Error('artifact feature is malformed');
    }
    const sourceProperties = JSON.parse(
      feature.properties.source_properties_json,
    ) as Record<string, unknown>;
    if (
      sourceProperties.osm_type !== feature.properties.osm_type ||
      sourceProperties.osm_id !== feature.properties.osm_id ||
      sourceProperties.category !== feature.properties.category
    ) {
      throw new Error(
        'artifact OSM identity does not match preserved source properties',
      );
    }
    const geometry = geometryReader.read(feature.geometry);
    const distance = DistanceOp.distance(candidate, geometry);
    const category = feature.properties.category;
    if (nearest[category] === undefined || distance < nearest[category]) {
      nearest[category] = distance;
    }
    if (distance <= radiusM) {
      matches.push(
        `${feature.properties.osm_type}/${feature.properties.osm_id}`,
      );
      included[category] = (included[category] ?? 0) + 1;
    }
  }
  matches.sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  const nearestRounded = Object.fromEntries(
    Object.entries(nearest)
      .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
      .map(([key, value]) => [key, Math.round(value * 100) / 100]),
  );
  return {
    candidate: {
      longitude: candidateLongitude,
      latitude: candidateLatitude,
      crs: SOURCE_CRS,
    },
    radiusM,
    coverageNote: provenance.coverageNote,
    sourceLicense: provenance.source.license,
    sourceAttribution: provenance.source.attribution,
    limitations: [
      'OSM feature matches describe mapped representations, not verified businesses or demand.',
      'The source extraction is provisional and is not an authoritative municipal boundary.',
      'No suitability score is calculated.',
    ],
    sourceAvailabilityStatus: provenance.source.availabilityStatus,
    sourceFeatureCount: provenance.featureCount,
    sourceUsableGeometryCount: provenance.source.validGeometryCount,
    bboxCandidateCount: features.length,
    indexSearchRadiusM: radiusM,
    exactFeatureCountsWithinRadius: Object.fromEntries(
      Object.entries(included).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)),
    ),
    exactFeatureCountWithinRadius: matches.length,
    matchedOsmKeys: matches,
    nearestDistanceMByCategory: nearestRounded,
    score: null,
    provenance: {
      sourceSha256: provenance.source.sha256,
      sourceSnapshotTimestampUtc: provenance.source.snapshotTimestampUtc,
      sourceFeatureCount: provenance.source.featureCount,
      analysisCrs: ANALYSIS_CRS,
    },
  };
}

export class CafeFlatGeobufIndex {
  readonly loadMs: number;
  private readonly bytes: Buffer;
  private readonly manifest: CafeArtifactManifest;

  private constructor(
    bytes: Buffer,
    manifest: CafeArtifactManifest,
    loadMs: number,
  ) {
    this.bytes = bytes;
    this.manifest = manifest;
    this.loadMs = loadMs;
  }

  static async load(artifactDir: string): Promise<CafeFlatGeobufIndex> {
    const started = performance.now();
    const manifestPath = resolve(artifactDir, 'manifest.json');
    const manifest = JSON.parse(
      await readFile(manifestPath, 'utf8'),
    ) as CafeArtifactManifest;
    if (
      manifest.artifactSchemaVersion !== '1' ||
      manifest.layer !== 'cafes' ||
      manifest.analysisCrs !== ANALYSIS_CRS ||
      typeof manifest.coverageNote !== 'string' ||
      manifest.source.sourceCrs !== SOURCE_CRS ||
      typeof manifest.source.license !== 'string' ||
      typeof manifest.source.attribution !== 'string' ||
      manifest.artifact.file !== 'cafes.fgb' ||
      !/^[0-9a-f]{64}$/.test(manifest.artifact.sha256) ||
      !/^[0-9a-f]{64}$/.test(manifest.source.sha256) ||
      !Number.isSafeInteger(manifest.featureCount) ||
      manifest.featureCount < 0 ||
      manifest.featureCount !== manifest.source.validGeometryCount ||
      !Array.isArray(manifest.categories) ||
      manifest.categories.length === 0 ||
      !Array.isArray(manifest.analysisBounds) ||
      manifest.analysisBounds.length !== 4 ||
      !manifest.analysisBounds.every(Number.isFinite)
    ) {
      throw new Error('café artifact manifest is unsupported');
    }
    const bytes = await readFile(resolve(artifactDir, manifest.artifact.file));
    const digest = createHash('sha256').update(bytes).digest('hex');
    if (
      digest !== manifest.artifact.sha256 ||
      bytes.byteLength !== manifest.artifact.sizeBytes
    ) {
      throw new Error('café artifact checksum or size mismatch');
    }
    return new CafeFlatGeobufIndex(
      bytes,
      manifest,
      performance.now() - started,
    );
  }

  async query(
    longitude: number,
    latitude: number,
    radiusM: number,
    timings?: CafeQueryTimings,
  ): Promise<CafeAnalysis> {
    const [x, y] = projectedCandidate(longitude, latitude);
    if (!Number.isFinite(radiusM) || radiusM <= 0 || radiusM > 5000) {
      throw new RangeError('radiusM must be in (0, 5000]');
    }
    const [minX, minY, maxX, maxY] = this.manifest.analysisBounds;
    const maximumSearchRadius =
      Math.max(
        Math.abs(x - minX),
        Math.abs(x - maxX),
        Math.abs(y - minY),
        Math.abs(y - maxY),
      ) + 1;
    let searchRadius = Math.min(radiusM, maximumSearchRadius);
    let analysis: CafeAnalysis | undefined;
    let indexMilliseconds = 0;
    let exactMilliseconds = 0;
    for (let attempt = 0; attempt < 32; attempt += 1) {
      const selected: CafeFeature[] = [];
      const indexStarted = performance.now();
      for await (const feature of deserialize(this.bytes, {
        rect: {
          minX: x - searchRadius,
          minY: y - searchRadius,
          maxX: x + searchRadius,
          maxY: y + searchRadius,
        },
      })) {
        selected.push(feature as unknown as CafeFeature);
      }
      indexMilliseconds += performance.now() - indexStarted;
      const exactStarted = performance.now();
      analysis = analyzeProjectedCafes(
        selected,
        longitude,
        latitude,
        radiusM,
        this.manifest,
      );
      exactMilliseconds += performance.now() - exactStarted;
      const everyCategoryHasAnInRadiusFeature = this.manifest.categories.every(
        (category) => {
          const nearest = analysis?.nearestDistanceMByCategory[category];
          return nearest !== undefined && nearest + 0.005 <= searchRadius;
        },
      );
      const coversArtifactExtent =
        x - searchRadius <= minX &&
        y - searchRadius <= minY &&
        x + searchRadius >= maxX &&
        y + searchRadius >= maxY;
      if (everyCategoryHasAnInRadiusFeature || coversArtifactExtent) break;
      if (searchRadius >= maximumSearchRadius) break;
      searchRadius = Math.min(maximumSearchRadius, searchRadius * 2);
    }
    if (!analysis)
      throw new Error('spatial index did not return a conclusive result');
    analysis.indexSearchRadiusM = searchRadius;
    if (timings) {
      timings.indexSelectionMs = indexMilliseconds;
      timings.exactGeometryMs = exactMilliseconds;
    }
    if (analysis.bboxCandidateCount > this.manifest.featureCount) {
      throw new Error('spatial index returned an invalid candidate count');
    }
    return analysis;
  }
}

export async function queryCafeArtifact(
  artifactDir: string,
  longitude: number,
  latitude: number,
  radiusM: number,
): Promise<CafeAnalysis> {
  const index = await CafeFlatGeobufIndex.load(artifactDir);
  return index.query(longitude, latitude, radiusM);
}
