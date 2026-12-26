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
        setError('Search blocked. Remove sensitive information, codes and links from your question.');
        return;
      }
      if (!response.ok) throw new Error();
      setResult(await response.json());
    } catch {
      if (!request.signal.aborted) setError('Search unavailable. Try again.');
    } finally {
      controller.current = undefined;
      setBusy(false);
    }
  }
  return (
    <aside className="web-answer" aria-label="Recherche Web" aria-live="polite">
      <header><Globe size={16} /> Web · outside Twilio documentation</header>
      <small>Only this question will be sent to external search engines. Remove any private information.</small>
      {busy ? (
        <button onClick={() => controller.current?.abort()}><LoaderCircle size={15} /> Cancel search</button>
      ) : (
        <button onClick={search} disabled={!session}>{result ? 'Refresh search' : 'Search the web'}</button>
      )}
      {error && <p role="alert">{error}</p>}
      {result && (
        <>
          <p>{result.answer || 'The available excerpts do not support a reliable answer.'}</p>
          {result.sources.map((source) => (
            <div key={source.url}>
              <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title} <ExternalLink size={13} /></a>
              <small>{source.excerpt}</small>
            </div>
          ))}
          <small>Retrieved {new Date(result.searched_at).toLocaleString('en-US')} · Temporary result</small>
        </>
      )}
    </aside>
  );
}
