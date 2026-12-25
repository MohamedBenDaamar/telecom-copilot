import Workspace from './workspace';
import type { Incident } from './explorer';

export const dynamic = 'force-dynamic';
type Status = { postgres: boolean; qdrant: boolean; worker?: boolean };

async function read<T>(route: string, acceptDegraded = false): Promise<T | null> {
  const base = process.env.API_INTERNAL_URL || 'http://127.0.0.1:8000';
  try {
    const response = await fetch(base + route, {
      cache: 'no-store',
      signal: AbortSignal.timeout(3500),
    });
    if (response.ok || (acceptDegraded && response.status === 503)) {
      return (await response.json()) as T;
    }
  } catch {
    return null;
  }
  return null;
}

export default async function Home() {
  const [health, incidents] = await Promise.all([
    read<Status>('/ready', true),
    read<Incident[]>('/api/v1/catalogue'),
  ]);
  const api = process.env.API_PUBLIC_URL || 'http://127.0.0.1:8000';
  return <Workspace webEnabled={process.env.WEB_SEARCH_ENABLED === '1'} api={api} health={health} incidents={incidents ?? []} />;
}
