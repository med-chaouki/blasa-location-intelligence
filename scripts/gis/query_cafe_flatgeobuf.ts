import { queryCafeArtifact } from './cafe_flatgeobuf.ts';

function options(argv: string[]): Map<string, string> {
  const parsed = new Map<string, string>();
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index];
    const value = argv[index + 1];
    if (!key?.startsWith('--') || value === undefined || parsed.has(key)) {
      throw new Error(
        'expected unique --artifact-dir, --longitude, --latitude, and --radius-m options',
      );
    }
    parsed.set(key, value);
  }
  return parsed;
}

try {
  const args = options(process.argv.slice(2));
  const artifactDir = args.get('--artifact-dir');
  const longitude = Number(args.get('--longitude'));
  const latitude = Number(args.get('--latitude'));
  const radiusM = Number(args.get('--radius-m'));
  if (
    !artifactDir ||
    !args.has('--longitude') ||
    !args.has('--latitude') ||
    !args.has('--radius-m')
  ) {
    throw new Error('all four options are required');
  }
  const result = await queryCafeArtifact(
    artifactDir,
    longitude,
    latitude,
    radiusM,
  );
  process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
} catch (error) {
  const message =
    error instanceof RangeError ? error.message : 'café artifact query failed';
  process.stderr.write(`${message}\n`);
  process.exitCode = 2;
}
