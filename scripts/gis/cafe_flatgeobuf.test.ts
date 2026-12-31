import assert from 'node:assert/strict';
import test from 'node:test';
import type { CafeArtifactManifest, CafeFeature } from './cafe_flatgeobuf.ts';
import { analyzeProjectedCafes } from './cafe_flatgeobuf.ts';

const provenance: CafeArtifactManifest = {
  artifactSchemaVersion: '1',
  layer: 'cafes',
  analysisCrs: 'EPSG:32629',
  coverageNote: 'synthetic fixture; not production coverage',
  featureCount: 4,
  categories: ['amenity=cafe'],
  analysisBounds: [499_000, -1_000, 502_100, 1_000],
  source: {
    name: 'synthetic-test-fixture',
    availabilityStatus: 'available',
    license: 'synthetic',
    attribution: 'synthetic fixture',
    relativePath: 'synthetic/cafes.geojsonl',
    snapshotTimestampUtc: 'unavailable',
    sha256: 'a'.repeat(64),
    featureCount: 4,
    validGeometryCount: 4,
    exclusionCounts: {},
    malformedRecordCount: 0,
    sourceCrs: 'EPSG:4326',
  },
  artifact: { file: 'cafes.fgb', sha256: 'b'.repeat(64), sizeBytes: 1 },
};

function feature(
  osmId: number,
  geometry: Record<string, unknown>,
  category = 'amenity=cafe',
): CafeFeature {
  return {
    type: 'Feature',
    geometry,
    properties: {
      osm_type: 'node',
      osm_id: osmId,
      category,
      source_properties_json: JSON.stringify({
        osm_type: 'node',
        osm_id: osmId,
        category,
      }),
    },
  };
}

test('projects WGS84 candidate and applies exact point/polygon distances at inclusive radius', () => {
  const result = analyzeProjectedCafes(
    [
      feature(1, { type: 'Point', coordinates: [501_000, 0] }),
      feature(
        2,
        {
          type: 'Polygon',
          coordinates: [
            [
              [500_100, -10],
              [500_120, -10],
              [500_120, 10],
              [500_100, 10],
              [500_100, -10],
            ],
          ],
        },
        'area-cafe',
      ),
    ],
    -9,
    0,
    1_000,
    provenance,
  );

  assert.equal(result.bboxCandidateCount, 2);
  assert.equal(result.exactFeatureCountWithinRadius, 2);
  assert.deepEqual(result.matchedOsmKeys, ['node/1', 'node/2']);
  assert.equal(result.nearestDistanceMByCategory['amenity=cafe'], 1_000);
  assert.equal(result.nearestDistanceMByCategory['area-cafe'], 100);
  assert.equal(result.score, null);
});

test('exact predicates reject bbox hits outside the metric radius and support multipart lines', () => {
  const result = analyzeProjectedCafes(
    [
      feature(3, { type: 'Point', coordinates: [501_000.1, 0] }),
      feature(
        4,
        {
          type: 'MultiLineString',
          coordinates: [
            [
              [500_020, 20],
              [500_030, 20],
            ],
            [
              [502_000, 100],
              [502_100, 100],
            ],
          ],
        },
        'multipart-cafe-context',
      ),
      feature(
        5,
        {
          type: 'Polygon',
          coordinates: [
            [
              [499_000, -1_000],
              [498_900, -1_000],
              [499_000, -1_100],
              [499_000, -1_000],
            ],
          ],
        },
        'bbox-only',
      ),
    ],
    -9,
    0,
    1_000,
    { ...provenance, featureCount: 3 },
  );

  assert.equal(result.exactFeatureCountWithinRadius, 1);
  assert.deepEqual(result.matchedOsmKeys, ['node/4']);
  assert.ok(
    Math.abs(
      result.nearestDistanceMByCategory['multipart-cafe-context'] -
        Math.sqrt(800),
    ) < 0.01,
  );
  assert.ok(result.nearestDistanceMByCategory['bbox-only'] > 1_000);
});

test('rejects invalid coordinates, radii, CRS metadata, and malformed feature properties', () => {
  assert.throws(
    () => analyzeProjectedCafes([], 181, 0, 100, provenance),
    RangeError,
  );
  assert.throws(
    () => analyzeProjectedCafes([], -9, 0, 0, provenance),
    RangeError,
  );
  assert.throws(
    () => analyzeProjectedCafes([], -9, 0, 5_001, provenance),
    RangeError,
  );
  assert.throws(
    () =>
      analyzeProjectedCafes([], -9, 0, 100, {
        ...provenance,
        analysisCrs: 'EPSG:4326',
      }),
    /CRS metadata/,
  );
  assert.throws(
    () =>
      analyzeProjectedCafes(
        [
          feature(
            6,
            { type: 'Point', coordinates: [500_000, 0] },
            'amenity=cafe',
          ),
        ].map((item) => ({
          ...item,
          properties: { ...item.properties, osm_id: Number.NaN },
        })),
        -9,
        0,
        100,
        provenance,
      ),
    /malformed/,
  );
});

test('returns deterministic results and keeps zero exact matches distinct from source availability', () => {
  const features = [feature(8, { type: 'Point', coordinates: [501_000, 0] })];
  const first = analyzeProjectedCafes(features, -9, 0, 100, provenance);
  const second = analyzeProjectedCafes(features, -9, 0, 100, provenance);
  assert.deepEqual(first, second);
  assert.equal(first.bboxCandidateCount, 1);
  assert.equal(first.exactFeatureCountWithinRadius, 0);
  assert.equal(first.sourceFeatureCount, provenance.featureCount);
});
