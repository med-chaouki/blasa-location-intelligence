import { z } from 'zod';

export const healthResponseSchema = z.object({
  status: z.literal('ok'),
  service: z.literal('blasa-api'),
});

export type HealthResponse = z.infer<typeof healthResponseSchema>;

export const databaseHealthResponseSchema = z.object({
  status: z.literal('connected'),
  postgis: z.object({
    available: z.boolean(),
    enabled: z.boolean(),
  }),
});

export type DatabaseHealthResponse = z.infer<
  typeof databaseHealthResponseSchema
>;

export const candidateAnalysisLayerSchema = z.enum([
  'cafes',
  'education',
  'offices-commercial',
  'transport',
  'roads',
]);

export const candidateAnalysisRequestV1Schema = z
  .object({
    apiVersion: z.literal('1'),
    longitude: z.number().finite().min(-180).max(180),
    latitude: z.number().finite().min(-90).max(90),
    radiusM: z.number().finite().positive().max(5000),
    layers: z
      .array(candidateAnalysisLayerSchema)
      .min(1)
      .max(5)
      .default([
        'cafes',
        'education',
        'offices-commercial',
        'transport',
        'roads',
      ])
      .refine((layers) => new Set(layers).size === layers.length, {
        message: 'layers must not contain duplicates',
      }),
  })
  .strict();

export type CandidateAnalysisRequestV1 = z.infer<
  typeof candidateAnalysisRequestV1Schema
>;

export const candidateAnalysisLayerResponseV1Schema = z
  .object({
    availability: z.enum([
      'available',
      'available_empty',
      'available_no_usable_geometries',
      'missing_file',
      'unreadable_source',
      'invalid_or_incomplete_source',
    ]),
    featureCount: z.number().int().nonnegative().nullable(),
    validGeometryCount: z.number().int().nonnegative().nullable(),
    exclusionCounts: z.record(z.string(), z.number().int().nonnegative()),
    countsWithinRadius: z
      .record(z.string(), z.number().int().nonnegative())
      .nullable(),
    nearestDistanceMByCategory: z
      .record(z.string(), z.number().nonnegative())
      .nullable(),
    mappedRoadLineLengthM: z.number().nonnegative().nullable(),
    sourceName: z.string().nullable(),
    snapshotTimestampUtc: z.string().nullable(),
    fileSha256: z
      .string()
      .regex(/^[0-9a-f]{64}$/)
      .nullable(),
    sourceCrs: z.string().nullable(),
    analysisCrs: z.literal('EPSG:32629'),
    coverageNote: z.string(),
  })
  .strict();

export const candidateAnalysisResponseV1Schema = z
  .object({
    apiVersion: z.literal('1'),
    status: z.enum(['complete', 'data_gaps']),
    candidate: z
      .object({
        longitude: z.number(),
        latitude: z.number(),
        crs: z.literal('EPSG:4326'),
      })
      .strict(),
    radiusM: z.number().positive(),
    score: z.null(),
    boundaryStatus: z.literal('provisional'),
    layers: z.record(
      candidateAnalysisLayerSchema,
      candidateAnalysisLayerResponseV1Schema,
    ),
    limitations: z.array(z.string()),
  })
  .strict();

export type CandidateAnalysisResponseV1 = z.infer<
  typeof candidateAnalysisResponseV1Schema
>;

export const candidateAnalysisErrorCodeSchema = z.enum([
  'INVALID_REQUEST',
  'ANALYSIS_UNAVAILABLE',
  'INTERNAL_ERROR',
]);

export const candidateAnalysisErrorV1Schema = z
  .object({
    apiVersion: z.literal('1'),
    status: z.literal('error'),
    error: z
      .object({
        code: candidateAnalysisErrorCodeSchema,
        message: z.string(),
      })
      .strict(),
  })
  .strict();

export type CandidateAnalysisErrorV1 = z.infer<
  typeof candidateAnalysisErrorV1Schema
>;
