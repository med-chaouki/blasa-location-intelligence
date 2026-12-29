import { Pool } from 'pg';
import { attachDatabasePool } from '@vercel/functions';

let pool: Pool | undefined;

export function getDatabasePool(): Pool {
  if (!pool) {
    const connectionString = process.env.DATABASE_URL;
    if (!connectionString) {
      throw new Error('DATABASE_URL is required for database access');
    }
    pool = new Pool({ connectionString, max: 3 });
    attachDatabasePool(pool);
  }
  return pool;
}

export async function getPostgisAvailability() {
  const result = await getDatabasePool().query<{
    available: boolean;
    enabled: boolean;
  }>(
    `SELECT
      EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'postgis') AS available,
      EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis') AS enabled`,
  );
  return result.rows[0];
}
