import type { IncomingMessage, ServerResponse } from 'node:http';
import { databaseHealthResponseSchema } from '@blasa/shared';
import { getPostgisAvailability } from '../server/database.js';

export default async function handler(
  req: IncomingMessage,
  res: ServerResponse,
) {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'GET') {
    res.setHeader('Allow', 'GET');
    res.statusCode = 405;
    res.end(JSON.stringify({ error: 'Method not allowed' }));
    return;
  }

  try {
    const postgis = await getPostgisAvailability();
    const response = databaseHealthResponseSchema.parse({
      status: 'connected',
      postgis,
    });
    res.statusCode = 200;
    res.end(JSON.stringify(response));
  } catch (error) {
    const code =
      error instanceof Error && 'code' in error
        ? String(error.code)
        : undefined;
    console.error('Database health check failed', {
      type: error instanceof Error ? error.name : 'Unknown',
      code,
      configured: Boolean(process.env.DATABASE_URL),
    });
    res.statusCode = 503;
    res.end(JSON.stringify({ status: 'unavailable' }));
  }
}
