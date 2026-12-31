import { CafeFlatGeobufIndex } from './cafe_flatgeobuf.ts';

const artifactDir = process.argv[2];
if (!artifactDir) throw new Error('artifact directory argument is required');
const cases = [
  { longitude: -7.62, latitude: 33.59, radiusM: 50 },
  { longitude: -7.62, latitude: 33.59, radiusM: 250 },
  { longitude: -7.62, latitude: 33.59, radiusM: 1_000 },
  { longitude: -7.62, latitude: 33.59, radiusM: 2_000 },
  { longitude: -7.6, latitude: 33.58, radiusM: 500 },
  { longitude: -7.6, latitude: 33.58, radiusM: 1_000 },
  { longitude: -7.65, latitude: 33.57, radiusM: 750 },
];
const memoryBefore = process.memoryUsage().rss;
const index = await CafeFlatGeobufIndex.load(artifactDir);
const memoryAfterLoad = process.memoryUsage().rss;
const rows = [];
for (const input of cases) {
  const timings = { indexSelectionMs: 0, exactGeometryMs: 0 };
  const result = await index.query(
    input.longitude,
    input.latitude,
    input.radiusM,
    timings,
  );
  rows.push({
    ...input,
    bboxCandidates: result.bboxCandidateCount,
    indexSearchRadiusM: result.indexSearchRadiusM,
    exactMatches: result.exactFeatureCountWithinRadius,
    ...timings,
  });
}
const warmSamples = [];
for (let indexNumber = 0; indexNumber < 5; indexNumber += 1) {
  const timings = { indexSelectionMs: 0, exactGeometryMs: 0 };
  await index.query(-7.62, 33.59, 1_000, timings);
  warmSamples.push(timings);
}
const mean = (values: number[]) =>
  values.reduce((sum, value) => sum + value, 0) / values.length;
process.stdout.write(
  `${JSON.stringify(
    {
      loadMs: index.loadMs,
      rssDeltaAfterLoadBytes: memoryAfterLoad - memoryBefore,
      candidateCases: rows,
      warmFiveQueryMeanMs: {
        indexSelection: mean(
          warmSamples.map((sample) => sample.indexSelectionMs),
        ),
        exactGeometry: mean(
          warmSamples.map((sample) => sample.exactGeometryMs),
        ),
      },
    },
    null,
    2,
  )}\n`,
);
