import { performance } from 'node:perf_hooks';
import { resolve } from 'node:path';
import {
  SpatialFlatGeobufSet,
  SPATIAL_LAYERS,
  type SpatialLayerName,
} from './spatial_flatgeobuf.ts';

const artifactDir = resolve(
  process.argv[2] ?? '.local-artifacts/phase-3.4.2/dataset-v3',
);
const candidates = [
  { longitude: -7.62, latitude: 33.59, radiusM: 250 },
  { longitude: -7.62, latitude: 33.59, radiusM: 1_000 },
  { longitude: -7.6, latitude: 33.58, radiusM: 500 },
];

async function main(): Promise<void> {
  const rssBefore = process.memoryUsage().rss;
  const loadStarted = performance.now();
  const artifact = await SpatialFlatGeobufSet.load(artifactDir);
  const loadWallMs = performance.now() - loadStarted;
  const rssAfterLoad = process.memoryUsage().rss;
  const perCandidate: Array<Record<string, number>> = [];
  for (const candidate of candidates) {
    const row: Record<string, number> = {};
    for (const layer of SPATIAL_LAYERS) {
      const start = performance.now();
      await artifact.query(
        layer as SpatialLayerName,
        candidate.longitude,
        candidate.latitude,
        candidate.radiusM,
      );
      row[layer] = Math.round((performance.now() - start) * 100) / 100;
    }
    perCandidate.push(row);
  }
  process.stdout.write(
    `${JSON.stringify(
      {
        datasetVersion: artifact.manifest.datasetVersion,
        candidateCount: candidates.length,
        candidates,
        measured: {
          loadAndChecksumMs: Math.round(loadWallMs * 100) / 100,
          indexLoadMs: Math.round(artifact.loadMs * 100) / 100,
          rssDeltaBytes: Math.max(0, rssAfterLoad - rssBefore),
          queryMsByCandidateAndLayer: perCandidate,
          totalQueries: candidates.length * SPATIAL_LAYERS.length,
        },
        note: 'Single local-process observation; RSS delta is not total resident memory and is not a Vercel performance claim.',
      },
      null,
      2,
    )}\n`,
  );
}

main().catch((error: unknown) => {
  const message =
    error instanceof Error ? error.message : 'unknown operational error';
  process.stderr.write(`spatial artifact benchmark failed: ${message}\n`);
  process.exitCode = 1;
});
