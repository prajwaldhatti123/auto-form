import { useEffect, useState } from 'react';

export type HealthState = {
  state: 'checking' | 'online' | 'offline';
  version?: string;
};

export function useHealth(): HealthState {
  const [health, setHealth] = useState<HealthState>({ state: 'checking' });

  useEffect(() => {
    let cancelled = false;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 4000);

    fetch('/api/v1/health', { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error('Health check failed');
        }

        const data = (await response.json()) as { status?: string; version?: string };

        if (!cancelled) {
          setHealth(
            data.status === 'ok'
              ? { state: 'online', version: data.version }
              : { state: 'offline' },
          );
        }
      })
      .catch(() => {
        if (!cancelled) {
          setHealth({ state: 'offline' });
        }
      })
      .finally(() => window.clearTimeout(timeout));

    return () => {
      cancelled = true;
      controller.abort();
      window.clearTimeout(timeout);
    };
  }, []);

  return health;
}
