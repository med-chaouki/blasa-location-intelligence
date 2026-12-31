import { resolve } from 'node:path';
import { SpatialFlatGeobufSet, SPATIAL_LAYERS } from './spatial_flatgeobuf.ts';

function argument(name: string): string {
  const index = process.argv.indexOf(name);
  if (index < 0 || !process.argv[index + 1]) {
    throw new Error(`missing ${name}`);
  }
  return process.argv[index + 1]!;
}

async function main(): Promise<void> {
  const requestedLayers = argument('--layer').split(',');
  if (
    requestedLayers.length === 0 ||
    requestedLayers.some(
      (layer) =>
        !SPATIAL_LAYERS.includes(layer as (typeof SPATIAL_LAYERS)[number]),
    )
  ) {
    throw new Error('unsupported layer');
  }
  const longitude = Number(argument('--longitude'));
  const latitude = Number(argument('--latitude'));
  const radiusM = Number(argument('--radius-m'));
  const started = performance.now();
  const artifact = await SpatialFlatGeobufSet.load(
    resolve(argument('--artifact-dir')),
  );
  const results = await Promise.all(
    requestedLayers.map((layer) =>
      artifact.query(
        layer as (typeof SPATIAL_LAYERS)[number],
        longitude,
        latitude,
        radiusM,
      ),
    ),
  );
  process.stdout.write(
    `${JSON.stringify({
      datasetVersion: artifact.manifest.datasetVersion,
      results,
      loadMs: artifact.loadMs,
      queryMs: performance.now() - started - artifact.loadMs,
    })}\n`,
  );
}

main().catch((error: unknown) => {
  const message =
    error instanceof Error ? error.message : 'unknown operational error';
  process.stderr.write(`spatial artifact query failed: ${message}\n`);
  process.exitCode = 1;
});
