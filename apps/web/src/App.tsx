import { useEffect, useState } from 'react';
import { databaseHealthResponseSchema } from '@blasa/shared';

export function App() {
  const name = import.meta.env.VITE_APP_NAME || 'BLASA';
  const [databaseStatus, setDatabaseStatus] = useState<
    'checking' | 'connected' | 'unavailable'
  >('checking');

  useEffect(() => {
    const controller = new AbortController();
    async function checkDatabase() {
      try {
        const response = await fetch('/api/database-health', {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error('Database unavailable');
        databaseHealthResponseSchema.parse(await response.json());
        setDatabaseStatus('connected');
      } catch {
        if (!controller.signal.aborted) setDatabaseStatus('unavailable');
      }
    }
    void checkDatabase();
    return () => controller.abort();
  }, []);

  return (
    <main className="min-h-screen bg-background text-foreground">
      <div className="mx-auto max-w-3xl px-6 py-16">
        <h1 className="text-3xl font-semibold">{name}</h1>
        <p className="mt-2 text-muted-foreground">
          Find the right place. Make smarter location decisions.
        </p>
        <p className="mt-4 text-sm text-muted-foreground" role="status">
          Database: {databaseStatus}
        </p>
      </div>
    </main>
  );
}
