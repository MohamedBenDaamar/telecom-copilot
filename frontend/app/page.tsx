import Explorer, { type Incident } from './explorer';

export const dynamic = 'force-dynamic';
type Status = { postgres: boolean; qdrant: boolean };

async function read<T>(route: string, acceptDegraded = false): Promise<T | null> {
  const base = process.env.API_INTERNAL_URL || 'http://127.0.0.1:8000';
  try {
    const response = await fetch(base + route, {
      cache: 'no-store', signal: AbortSignal.timeout(3500),
    });
    if (response.ok || (acceptDegraded && response.status === 503)) {
      return await response.json() as T;
    }
  } catch {
    return null;
  }
  return null;
}

export default async function Home() {
  const [health, incidents] = await Promise.all([
    read<Status>('/ready', true), read<Incident[]>('/api/v1/examples'),
  ]);
  const docs = (process.env.API_PUBLIC_URL || 'http://127.0.0.1:8000') + '/docs';
  return (
    <>
      <header><div className="wrap flex items-center justify-between">
        <div className="flex items-center gap-3 font-bold tracking-tight text-lg">
          <svg viewBox="0 0 32 32" aria-hidden="true" width="32" height="32">
            <rect width="32" height="32" rx="9" fill="#64e4ca"/>
            <path d="M8 21V16M13 24V9M18 21V12M23 18V7" stroke="#102d3a" strokeWidth="3" strokeLinecap="round"/>
          </svg>
          TelecomCopilot
        </div>
        <a className="docs" href={docs}>Doc API ↗</a>
      </div></header>
      <main className="wrap">
        <div className="eyebrow">ASSISTANCE TECHNIQUE &nbsp; / &nbsp; TWILIO</div>
        <h1>Diagnostic SMS</h1>
        <p className="intro">Identifiez la cause possible d’un échec de livraison à partir du code ou du symptôme.</p>
        {incidents?.length ? <Explorer incidents={incidents}/> :
          <div className="panel p-6 my-8" role="alert">Fiches indisponibles. <a href="/">Réessayer</a></div>}
        <footer className="flex flex-wrap gap-x-5 gap-y-3 items-center">
          <b>État des services</b>
          {([['API', !!health], ['PostgreSQL', health?.postgres], ['Qdrant', health?.qdrant]] as const)
            .map(([name, ok]) => <span key={name} data-service={name} data-ready={String(ok)}>
              {name} · {ok === undefined ? 'inconnu' : ok ? 'disponible' : 'indisponible'}
            </span>)}
          <a className="sm:ml-auto" href="/">Actualiser</a>
        </footer>
      </main>
    </>
  );
}
