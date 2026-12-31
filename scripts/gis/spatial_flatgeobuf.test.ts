import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import {
  analyzeSpatialFeatures,
  SpatialFlatGeobufSet,
  type SpatialArtifactManifest,
  type SpatialFeature,
  type SpatialLayerName,
} from './spatial_flatgeobuf.ts';

const layers: SpatialLayerName[] = [
  'cafes',
  'education',
  'offices-commercial',
  'transport',
  'roads',
];

const manifest = {
  artifactSchemaVersion: '2',
  datasetVersion: 'synthetic-v1',
  analysisCrs: 'EPSG:32629',
  coverageNote: 'synthetic fixture',
  layers: Object.fromEntries(
    layers.map((layer) => [
      layer,
      {
        file: `${layer}.fgb`,
        sha256: 'a'.repeat(64),
        sizeBytes: 1,
        featureCount: 1,
        categories: ['test'],
        geometryTypeCounts: { LineString: 1 },
        analysisBounds: [499_000, -1_000, 501_000, 1_000],
        source: {
          name: 'synthetic',
          relativePath: 'synthetic.geojsonl',
          sha256: 'b'.repeat(64),
          snapshotTimestampUtc: 'unavailable',
          featureCount: 1,
          validGeometryCount: 1,
          exclusionCounts: {},
          malformedRecordCount: 0,
          availabilityStatus: 'available',
          sourceCrs: 'EPSG:4326',
          license: 'synthetic',
          attribution: 'synthetic',
        },
      },
    ]),
  ),
} as unknown as SpatialArtifactManifest;

function feature(
  id: number,
  geometry: Record<string, unknown>,
  category = 'test',
): SpatialFeature {
  const source = { osm_type: 'way', osm_id: id, category };
  return {
    type: 'Feature',
    geometry,
    properties: {
      osm_type: source.osm_type,
      osm_id: source.osm_id,
      category_json: JSON.stringify(category),
      source_properties_json: JSON.stringify(source),
    },
  };
}

test('all five supported layer names produce a typed result for valid indexed features', () => {
  for (const layer of layers) {
    const result = analyzeSpatialFeatures(
      layer,
      [
        feature(1, {
          type: 'LineString',
          coordinates: [
            [499_000, 0],
            [501_000, 0],
          ],
        }),
      ],
      -9,
      0,
      1_000,
      manifest,
    );
    assert.equal(result.layer, layer);
    if (layer === 'roads') {
      assert.equal(result.mappedLineLengthWithinRadiusM, 2_000);
    } else {
      assert.deepEqual(result.includedFeatureCountsWithinRadius, { test: 1 });
    }
  }
});

test('road clipping uses the full line geometry and excludes non-line representations', () => {
  const roadManifest = structuredClone(manifest);
  roadManifest.layers.roads.geometryTypeCounts = {
    LineString: 1,
    Point: 1,
    Polygon: 1,
  };
  roadManifest.layers.roads.source.featureCount = 3;
  roadManifest.layers.roads.source.validGeometryCount = 3;
  roadManifest.layers.roads.featureCount = 3;
  const result = analyzeSpatialFeatures(
    'roads',
    [
      feature(
        2,
        {
          type: 'LineString',
          coordinates: [
            [499_000, 0],
            [501_000, 0],
          ],
        },
        'road',
      ),
      feature(3, { type: 'Point', coordinates: [500_000, 0] }, 'walking-node'),
    ],
    -9,
    0,
    1_000,
    roadManifest,
  );
  assert.equal(result.mappedLineLengthWithinRadiusM, 2_000);
  assert.equal(result.unsupportedForRoadLengthCount, 2);
  assert.deepEqual(result.includedFeatureCountsWithinRadius, { road: 1 });
});

test('available zero-match results remain available and malformed identity fails', () => {
  const zero = analyzeSpatialFeatures('education', [], -9, 0, 100, manifest);
  assert.equal(zero.availability, 'available');
  assert.deepEqual(zero.includedFeatureCountsWithinRadius, {});
  assert.throws(
    () =>
      analyzeSpatialFeatures(
        'education',
        [
          {
            ...feature(4, { type: 'Point', coordinates: [500_000, 0] }),
            properties: {
              ...feature(4, { type: 'Point', coordinates: [500_000, 0] })
                .properties,
              osm_id: 99,
            },
          },
        ],
        -9,
        0,
        100,
        manifest,
      ),
    /identity mismatch/,
  );
});

test('source exclusions make availability explicit without changing zero counts', () => {
  const withExclusion = structuredClone(manifest);
  withExclusion.layers.transport.source.exclusionCounts = { null_geometry: 3 };
  const result = analyzeSpatialFeatures(
    'transport',
    [],
    -9,
    0,
    100,
    withExclusion,
  );
  assert.equal(result.availability, 'available_with_exclusions');
  assert.deepEqual(result.includedFeatureCountsWithinRadius, {});
  assert.deepEqual(result.sourceExclusionCounts, { null_geometry: 3 });
});

test('artifact set loading verifies every layer file checksum and fails closed', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'blasa-spatial-artifacts-'));
  try {
    const bytes = Buffer.from('synthetic artifact bytes');
    const hash = createHash('sha256').update(bytes).digest('hex');
    const loadManifest = structuredClone(manifest);
    loadManifest.layers = Object.fromEntries(
      layers.map((layer) => [
        layer,
        {
          ...loadManifest.layers[layer],
          sha256: hash,
          sizeBytes: bytes.length,
          source: {
            ...loadManifest.layers[layer].source,
            sha256: 'c'.repeat(64),
          },
        },
      ]),
    ) as SpatialArtifactManifest['layers'];
    for (const layer of layers) {
      await writeFile(join(directory, `${layer}.fgb`), bytes);
    }
    await writeFile(
      join(directory, 'manifest.json'),
      JSON.stringify(loadManifest),
      'utf8',
    );
    const loaded = await SpatialFlatGeobufSet.load(directory);
    assert.equal(loaded.manifest.datasetVersion, 'synthetic-v1');

    await writeFile(join(directory, 'roads.fgb'), Buffer.from('tampered'));
    await assert.rejects(
      () => SpatialFlatGeobufSet.load(directory),
      /checksum or size mismatch/,
    );
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});
