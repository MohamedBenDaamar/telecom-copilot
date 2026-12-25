'use client';

import { useEffect, useRef, useState } from 'react';
import { fetchEventSource } from '@microsoft/fetch-event-source';

export type Citation = {
  citation_id: string;
  passage_id: string;
  title: string;
  code: string;
  section: string;
  source: string;
  content: string;
  score: number | null;
  ranking?: Rank;
};
type Rank = {
  passage_id: string;
  dense: number | null;
  bm25: number | null;
  rrf: number;
  logit: number;
  rank: number;
  selected: number;
};
function attachRanking(citations: Citation[], ranking: Rank[] = []): Citation[] {
  return citations.map((c) => ({ ...c, ranking: ranking.find((r) => r.passage_id === c.passage_id) }));
}
type Times = { first: number; total: number };
export type Turn = {
  request_id: string;
  prompt: string;
  parameters?: { top_k: number; filters: { category?: string | null; code?: string | null } };
  result: {
    ranking?: Rank[];
    answer: string;
    citations: Citation[];
    status: 'answered' | 'abstained' | 'guidance' | 'partial';
    route?: {
      tool: string;
      codes: string[];
      missing: string[];
      category?: string | null;
      cursor?: number | null;
      reason?: string | null;
    } | null;
    notice?: string | null;
    abstention_reason?: string | null;
  };
  times?: Times;
};
type Session = { id: string; title: string };
export type Options = { top_k: number; category: string; code: string };
export const phases = {
  connecting: 'Connexion au service',
  preparing: 'Préparation de la conversation',
  reranking: 'Classement des passages',
  retrieving: 'Recherche des passages',
  loading: 'Préparation du modèle',
  planning: 'Interprétation de la demande',
  generating: 'Génération et vérification',
  receiving: 'Réception de la réponse',
};
type Pending = {
  request?: string;
  prompt: string;
  phase: keyof typeof phases;
  started: number;
  answer: string;
  citations: Citation[];
};
const indexKey = 'telecom.sessions.v1';
const selectedKey = 'telecom.active';
const timingKey = (id: string) => 'telecom.timing.' + id;

function read<T>(key: string, fallback: T): T {
  try {
    return JSON.parse(localStorage.getItem(key) ?? 'null') ?? fallback;
  } catch {
    return fallback;
  }
}
function write(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}
class StreamError extends Error {}

export function useChat(api: string) {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [active, setActive] = useState('');
  const [turns, setTurns] = useState<Turn[]>([]);
  const [restoring, setRestoring] = useState(true);
  const [pending, setPending] = useState<Pending | null>(null);
  const [attempt, setAttempt] = useState('');
  const [message, setMessage] = useState('');
  const [storageUnavailable, setStorageUnavailable] = useState(false);
  const inFlight = useRef<AbortController | null>(null);
  const history = useRef<AbortController | null>(null);

  async function select(id: string) {
    if (inFlight.current) return;
    history.current?.abort();
    history.current = null;
    setMessage('');
    setAttempt('');
    setActive(id);
    setTurns([]);
    if (!write(selectedKey, id)) setStorageUnavailable(true);
    setRestoring(!!id);
    if (!id) return;
    const controller = new AbortController();
    history.current = controller;
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const res = await fetch(api + '/api/v1/sessions/' + encodeURIComponent(id) + '/history', {
        cache: 'no-store',
        signal: controller.signal,
      });
      if (!res.ok) throw new Error();
      const rows: Turn[] = await res.json();
      if (history.current === controller) {
        setTurns(
          rows.map((row) => ({
            ...row,
            result: { ...row.result, citations: attachRanking(row.result.citations, row.result.ranking) },
            times: read(timingKey(row.request_id), undefined),
          })),
        );
        const saved = read<Session[]>(indexKey, []);
        if (rows.length && !saved.some((s) => s.id === id)) {
          const updated = [{ id, title: rows[0].prompt.slice(0, 90) }, ...saved];
          setSessions(updated);
          if (!write(indexKey, updated)) setStorageUnavailable(true);
        }
      }
    } catch {
      if (history.current === controller)
        setMessage('Historique indisponible. Sélectionnez à nouveau cette conversation pour la recharger.');
    } finally {
      clearTimeout(timeout);
      if (history.current === controller) setRestoring(false);
    }
  }

  useEffect(() => {
    const saved = read<Session[]>(indexKey, []);
    if (Array.isArray(saved)) setSessions(saved);
    void select(read(selectedKey, ''));
    return () => {
      history.current?.abort();
      history.current = null;
      inFlight.current?.abort();
    };
  }, [api]);

  async function forget() {
    if (!active || restoring || inFlight.current) return;
    if (!window.confirm('Supprimer cette conversation et ses sources de l’historique ?')) return;
    setRestoring(true);
    const controller = new AbortController();
    inFlight.current = controller;
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch(api + '/api/v1/sessions/' + encodeURIComponent(active), {
        method: 'DELETE',
        signal: controller.signal,
      });
      if (response.status !== 204) throw new Error();
      const kept = read<Session[]>(indexKey, sessions).filter((item) => item.id !== active);
      setSessions(kept);
      if (!write(indexKey, kept)) setStorageUnavailable(true);
      try {
        for (const turn of turns) localStorage.removeItem(timingKey(turn.request_id));
      } catch {
        setStorageUnavailable(true);
      }
      inFlight.current = null;
      await select('');
      return true;
    } catch {
      setMessage('Suppression impossible. Vérifiez le service ou attendez la fin du traitement.');
    } finally {
      clearTimeout(timeout);
      setRestoring(false);
      inFlight.current = null;
    }
  }

  async function send(prompt: string, options: Options) {
    if (inFlight.current || restoring || !prompt.trim()) return;
    const controller = new AbortController();
    inFlight.current = controller;
    const id = active || crypto.randomUUID();
    // Retain the UUID even if the connection drops between the commit and done.
    if (!write(selectedKey, id)) setStorageUnavailable(true);
    const started = performance.now();
    const elapsed = () => performance.now() - started;
    setActive(id);
    setMessage('');
    setAttempt(prompt);
    setPending({ prompt, started, phase: 'connecting', answer: '', citations: [] });
    let request = '',
      answer = '';
    let sources: Citation[] | undefined, first: number | undefined;
    let finished = false;
    const invalid = () =>
      new StreamError('Flux incomplet. Consultez l’historique avant de renvoyer la question.');
    try {
      await fetchEventSource(api + '/api/v1/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: id,
          prompt,
          top_k: options.top_k,
          filters: {
            category: options.category || null,
            code: options.code || null,
          },
        }),
        signal: controller.signal,
        openWhenHidden: true,
        async onopen(response) {
          if (response.status === 409)
            throw new StreamError('Une autre opération est en cours dans cette conversation.');
          if (response.status === 422)
            throw new StreamError('Paramètres invalides. Vérifiez la question et les filtres (422).');
          if (!response.ok)
            throw new StreamError(
              'Service de conversation indisponible (' +
                response.status +
                '). Vérifiez le moteur local et les services.',
            );
          if (!response.headers.get('content-type')?.startsWith('text/event-stream')) throw invalid();
        },
        onmessage({ event, data }) {
          if (controller.signal.aborted || finished || (!event && !data)) return;
          const frame = JSON.parse(data);
          if (event === 'error')
            throw new StreamError('Le traitement a échoué. Vérifiez les services et consultez l’historique.');
          if (event === 'status') {
            if (
              frame.session_id !== id ||
              !frame.request_id ||
              (request && frame.request_id !== request) ||
              sources ||
              !['preparing', 'retrieving', 'reranking', 'loading', 'planning', 'generating'].includes(
                frame.phase,
              )
            )
              throw invalid();
            request = frame.request_id;
            setPending((prev) => prev && { ...prev, request, phase: frame.phase });
          } else if (event === 'sources' && request && !sources && Array.isArray(frame.sources)) {
            sources = frame.sources;
            setPending((prev) => prev && { ...prev, citations: frame.sources });
          } else if (
            event === 'token' &&
            request &&
            (sources || frame.provisional === true) &&
            typeof frame.text === 'string' &&
            frame.text
          ) {
            first ??= elapsed();
            answer += frame.text;
            setPending((prev) => prev && { ...prev, phase: 'receiving', answer: prev.answer + frame.text });
          } else if (
            event === 'correction' &&
            sources &&
            first !== undefined &&
            typeof frame.text === 'string' &&
            frame.text
          ) {
            answer = frame.text;
            setPending((prev) => prev && { ...prev, answer });
          } else if (
            event === 'done' &&
            sources &&
            first !== undefined &&
            frame.request_id === request &&
            frame.session_id === id
          ) {
            if (frame.answer !== undefined && frame.answer !== answer) throw invalid();
            const times = { first, total: elapsed() };
            const allowed = sources.length ? ['answered', 'partial'] : ['guidance', 'abstained'];
            if (!allowed.includes(frame.status) || (frame.status === 'partial' && !frame.notice))
              throw invalid();
            finished = true;
            const turn: Turn = {
              request_id: request,
              prompt: frame.prompt ?? prompt,
              parameters: frame.parameters,
              result: {
                answer,
                citations: attachRanking(sources, frame.ranking),
                status: frame.status,
                route: frame.route,
                notice: frame.notice,
                abstention_reason: frame.abstention_reason,
              },
              times,
            };
            setTurns((prev) => [...prev, turn]);
            setPending(null);
            const item = sessions.find((s) => s.id === id) ?? { id, title: turn.prompt.slice(0, 90) };
            const others = read<Session[]>(indexKey, sessions);
            const updated = [item, ...others.filter((s) => s.id !== id)];
            setSessions(updated);
            if (!write(indexKey, updated) || !write(selectedKey, id) || !write(timingKey(request), times))
              setStorageUnavailable(true);
          } else throw invalid();
        },
        onclose() {
          if (!finished) throw invalid();
        },
        // Throwing prevents the library from replaying this non-idempotent POST.
        onerror(err) {
          throw err;
        },
      });
      if (controller.signal.aborted && !finished) setMessage('Génération arrêtée.');
    } catch (err) {
      setMessage(
        err instanceof StreamError
          ? err.message
          : 'Connexion interrompue. Vérifiez le service et consultez l’historique avant de réessayer.',
      );
    } finally {
      setPending(null);
      inFlight.current = null;
    }
  }

  function rename() {
    const item = sessions.find((s) => s.id === active);
    if (!item || pending) return;
    const title = window.prompt('Nom local de la conversation', item.title)?.trim().slice(0, 90);
    if (!title) return;
    const next = sessions.map((s) => (s.id === active ? { ...s, title } : s));
    setSessions(next);
    if (!write(indexKey, next)) setStorageUnavailable(true);
  }
  return {
    rename,
    sessions,
    active,
    select,
    turns,
    pending,
    restoring,
    send,
    forget,
    message,
    attempt,
    storageUnavailable,
    stop: () => inFlight.current?.abort(),
  };
}
