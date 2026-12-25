'use client';

import { useEffect, useRef, useState } from 'react';
import { ExternalLink, Globe, LoaderCircle } from 'lucide-react';
import type { Turn } from './use-chat';

type Result = {
  answer: string | null;
  sources: { title: string; url: string; excerpt: string }[];
  searched_at: string;
};

export default function WebAnswer({ api, session, turn }: { api: string; session: string; turn: Turn }) {
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const controller = useRef<AbortController>();
  useEffect(() => () => controller.current?.abort(), []);

  async function search() {
    if (controller.current || !session) return;
    const request = new AbortController();
    controller.current = request;
    setBusy(true);
    setError('');
    setResult(undefined);
    try {
      const response = await fetch(api + '/api/v1/web', {
        method: 'POST',
        signal: request.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: session, request_id: turn.request_id, question: turn.prompt }),
      });
      if (response.status === 422) {
        setError('Recherche bloquée. Retirez les données sensibles, codes et liens de votre question.');
        return;
      }
      if (!response.ok) throw new Error();
      setResult(await response.json());
    } catch {
      if (!request.signal.aborted) setError('Recherche indisponible. Vous pouvez réessayer.');
    } finally {
      controller.current = undefined;
      setBusy(false);
    }
  }
  return (
    <aside className="web-answer" aria-label="Recherche Web" aria-live="polite">
      <header><Globe size={16} /> Web · hors documentation Twilio</header>
      <small>Seule cette question sera envoyée à des moteurs externes. Retirez toute donnée privée.</small>
      {busy ? (
        <button onClick={() => controller.current?.abort()}><LoaderCircle size={15} /> Annuler la recherche</button>
      ) : (
        <button onClick={search} disabled={!session}>{result ? 'Actualiser la recherche' : 'Chercher sur le Web'}</button>
      )}
      {error && <p role="alert">{error}</p>}
      {result && (
        <>
          <p>{result.answer || 'Les extraits disponibles ne suffisent pas pour confirmer une réponse.'}</p>
          {result.sources.map((source) => (
            <div key={source.url}>
              <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title} <ExternalLink size={13} /></a>
              <small>{source.excerpt}</small>
            </div>
          ))}
          <small>Consultation du {new Date(result.searched_at).toLocaleString('fr-FR')} · Résultat temporaire</small>
        </>
      )}
    </aside>
  );
}
