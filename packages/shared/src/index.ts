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
