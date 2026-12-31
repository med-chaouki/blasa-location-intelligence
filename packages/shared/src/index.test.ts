import test from 'node:test';
import assert from 'node:assert/strict';
import {
  candidateAnalysisErrorV1Schema,
  candidateAnalysisResponseV1Schema,
  candidateAnalysisRequestV1Schema,
} from './index.ts';

test('candidate analysis v1 request applies bounded defaults', () => {
  const parsed = candidateAnalysisRequestV1Schema.parse({
    apiVersion: '1',
    longitude: -7.62,
    latitude: 33.59,
    radiusM: 1000,
  });
  assert.equal(parsed.layers.length, 5);
});

test('candidate analysis request rejects out-of-range and duplicate inputs', () => {
  assert.equal(
    candidateAnalysisRequestV1Schema.safeParse({
      apiVersion: '1',
      longitude: 181,
      latitude: 33,
      radiusM: 100,
    }).success,
    false,
  );
  assert.equal(
    candidateAnalysisRequestV1Schema.safeParse({
      apiVersion: '1',
      longitude: -7,
      latitude: 33,
      radiusM: 5001,
    }).success,
    false,
  );
  assert.equal(
    candidateAnalysisRequestV1Schema.safeParse({
      apiVersion: '1',
      longitude: -7,
      latitude: 33,
      radiusM: 100,
      layers: ['cafes', 'cafes'],
    }).success,
    false,
  );
});

test('candidate analysis stable error schema rejects unknown codes', () => {
  assert.equal(
    candidateAnalysisErrorV1Schema.safeParse({
      apiVersion: '1',
      status: 'error',
      error: { code: 'INVALID_REQUEST', message: 'Invalid request.' },
    }).success,
    true,
  );
  assert.equal(
    candidateAnalysisErrorV1Schema.safeParse({
      apiVersion: '1',
      status: 'error',
      error: { code: 'DATABASE_FAILURE', message: 'no' },
    }).success,
    false,
  );
});

test('candidate response distinguishes available zero matches from missing data', () => {
  const base = {
    apiVersion: '1',
    status: 'data_gaps',
    candidate: { longitude: -7.62, latitude: 33.59, crs: 'EPSG:4326' },
    radiusM: 500,
    score: null,
    boundaryStatus: 'provisional',
    limitations: ['OSM coverage is incomplete.'],
  } as const;
  const result = candidateAnalysisResponseV1Schema.safeParse({
    ...base,
    layers: {
      cafes: {
        availability: 'available',
        featureCount: 10,
        validGeometryCount: 10,
        exclusionCounts: {},
        countsWithinRadius: {},
        nearestDistanceMByCategory: {},
        mappedRoadLineLengthM: null,
        sourceName: 'OSM',
        snapshotTimestampUtc: null,
        fileSha256: 'a'.repeat(64),
        sourceCrs: 'EPSG:4326',
        analysisCrs: 'EPSG:32629',
        coverageNote: 'Incomplete mapped coverage.',
      },
      transport: {
        availability: 'missing_file',
        featureCount: null,
        validGeometryCount: null,
        exclusionCounts: {},
        countsWithinRadius: null,
        nearestDistanceMByCategory: null,
        mappedRoadLineLengthM: null,
        sourceName: null,
        snapshotTimestampUtc: null,
        fileSha256: null,
        sourceCrs: null,
        analysisCrs: 'EPSG:32629',
        coverageNote: 'Source unavailable; not zero nearby features.',
      },
    },
  });
  assert.equal(result.success, true);
});
