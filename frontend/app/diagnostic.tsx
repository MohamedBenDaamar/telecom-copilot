import {
  ArrowUpRight,
  RefreshCw,
  GitCompareArrows,
  ShieldCheck,
  Smartphone,
  MessageSquareWarning,
  Radio,
  Timer,
  Gauge,
  Clock3,
  BookOpen,
  ExternalLink,
  X,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import type { Citation, Turn } from './use-chat';

const starters = [
  [
    GitCompareArrows,
    'Compare two codes',
    'How do errors 30003 and 30007 differ, and what should I check for each one?',
  ],
  [
    Smartphone,
    'Unreachable phone',
    'My SMS failed with error 30003. What should the recipient check on their phone?',
  ],
  [
    ShieldCheck,
    'Message filtering',
    'What does error 30007 mean and how can I tell whether my SMS was filtered?',
  ],
  [
    MessageSquareWarning,
    'Destination number',
    'How do errors 30005 and 30006 differ for a destination number?',
  ],
] as const;

export function Welcome({
  choose,
  incidents,
  children,
}: {
  choose: (value: string) => void;
  incidents: { code: string; title: string }[];
  children: React.ReactNode;
}) {
  const [page, setPage] = useState(0);
  const available = starters.filter(([, , q]) =>
    q.match(/\d{5}/g)?.every((c) => incidents.some((d) => d.code === c)),
  );
  const more = incidents.map(
    (d) =>
      [
        BookOpen,
        d.title,
        `What does error ${d.code} mean and what checks does the documentation recommend?`,
      ] as const,
  );
  const pages = [...available, ...more];
  const items = pages.slice(page * 4, page * 4 + 4);
  return (
    <div className="welcome">
      <div className="hero">
        <div className="hero-art" aria-hidden="true" />
        <div className="hero-copy">
          <div className="kicker">
            <Radio size={16} /> SMS delivery
          </div>
          <h1>
            What went
            <br />
            <em>wrong?</em>
          </h1>
        </div>
      </div>
      {children}
      {pages.length > 0 && (
        <div className="examples-label">
          <h2>Explore {incidents.length} error codes</h2>
          {pages.length > 4 && (
            <button
              className="rotate-examples"
              onClick={() => setPage((page + 1) % Math.ceil(pages.length / 4))}
            >
              <RefreshCw size={13} /> More examples
            </button>
          )}
        </div>
      )}
      <div className="starters grid sm:grid-cols-2">
        {items.map(([Icon, label, prompt]) => (
          <button key={prompt} onClick={() => choose(prompt)} title={prompt}>
            <i>
              <Icon size={19} strokeWidth={1.8} />
            </i>
            <span>
              <strong>{label}</strong>
              <span className="example-text">{prompt}</span>
            </span>
            <ArrowUpRight size={17} />
          </button>
        ))}
      </div>
    </div>
  );
}

const format = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const percent = (score: number) => format.format(100 * score) + '%';
export function Elapsed({ started }: { started: number }) {
  const [now, set] = useState(started);
  useEffect(() => {
    const timer = setInterval(() => set(performance.now()), 200);
    return () => clearInterval(timer);
  }, [started]);
  return <span className="tabular-nums">{((now - started) / 1000).toFixed(1)} s</span>;
}

export function Metrics({ turn }: { turn: Turn }) {
  const sources = turn.result.citations;
  const scores = sources.flatMap((s) => (s.score == null ? [] : [s.score]));
  return (
    <div className="metrics flex flex-wrap gap-x-5 gap-y-2">
      {turn.times && (
        <>
          <span title="First public response fragment received by the browser">
            <Timer /> First token <b>{format.format(turn.times.first / 1000)} s</b>
          </span>
          <span title="Time from sending the question to receiving the final event">
            <Clock3 /> Total <b>{format.format(turn.times.total / 1000)} s</b>
          </span>
        </>
      )}
      {scores.length > 0 && (
        <span title="Average relevance of cited passages. This score does not measure accuracy.">
          <Gauge /> {sources.some((c) => c.ranking) ? 'BGE relevance' : 'Legacy score'}{' '}
          <b>{percent(scores.reduce((a, b) => a + b, 0) / scores.length)}</b>
        </span>
      )}
    </div>
  );
}

export function CitedText({
  text,
  sources,
  open,
}: {
  text: string;
  sources: Citation[];
  open: (source: Citation) => void;
}) {
  // Separate diagnostics by the cited code, keeping the validated words intact.
  const byMarker = new Map(sources.map((c) => ['[' + c.citation_id + ']', c]));
  const paragraphs: string[] = [];
  let previous: string | undefined;
  for (const sentence of text.split(/(?<=\][.!?])\s+/)) {
    const code = byMarker.get(sentence.match(/\[C\d+\]/)?.[0] ?? '')?.code;
    if (paragraphs.length && previous === code) paragraphs[paragraphs.length - 1] += ' ' + sentence;
    else paragraphs.push(sentence);
    previous = code;
  }
  return (
    <div className="prose-answer">
      {paragraphs.map((paragraph, index) => (
        <p key={index}>
          {paragraph.split(/(\[C\d+\]|\b3\d{4}\b)/g).map((part, i) => {
            const source = byMarker.get(part);
            if (source)
              return (
                <button key={i} className="citation" title={source.title} onClick={() => open(source)}>
                  {source.citation_id}
                </button>
              );
            return /^3\d{4}$/.test(part) ? <strong key={i}>{part}</strong> : part;
          })}
        </p>
      ))}
    </div>
  );
}

export function Evidence({
  sources,
  selected,
  show,
  close,
}: {
  sources: Citation[];
  selected?: Citation;
  show: (item: Citation) => void;
  close: () => void;
}) {
  return (
    <aside className="evidence" aria-label="Answer sources">
      <div className="bar">
        <BookOpen size={18} />
        Sources <span className="count">{sources.length}</span>
        <button className="icon ml-auto" aria-label="Close sources" onClick={close}>
          <X size={20} />
        </button>
      </div>
      {!sources.length ? (
        <p className="empty-source">Cited passages will appear here once the answer has been checked.</p>
      ) : (
        <div className="source-list">
          {sources.map((c) => (
            <section key={c.passage_id} className={selected === c ? 'selected' : ''}>
              <button className="source-head" onClick={() => show(c)} aria-expanded={selected === c}>
                <span className="flex gap-2 items-center">
                  <b className="citation">{c.citation_id}</b> Error {c.code}
                  <span className="ml-auto">{c.score == null ? 'Fiche' : percent(c.score)}</span>
                </span>
                <strong>{c.title}</strong>
                <span>{c.section}</span>
              </button>
              {selected === c && (
                <div className="source-body">
                  <div className="flex justify-between gap-2">
                    {c.score == null ? (
                      <span>Catalog definition · original excerpt</span>
                    ) : (
                      <>
                        <span>{c.ranking ? 'Cross-Encoder · BGE' : 'Legacy score'}</span>
                        <b>{percent(c.score)}</b>
                      </>
                    )}
                  </div>
                  {c.ranking && (
                    <details className="trace">
                      <summary>Retrieval rank {c.ranking.rank}</summary>
                      <dl>
                        {Object.entries({
                          Dense: c.ranking.dense,
                          BM25: c.ranking.bm25,
                          RRF: c.ranking.rrf,
                          'Raw BGE score': c.ranking.logit,
                        }).map(([name, value]) => (
                          <div key={name}>
                            <dt>{name}</dt>
                            <dd>{value?.toFixed(4) ?? '—'}</dd>
                          </div>
                        ))}
                      </dl>
                      <code>{c.passage_id}</code>
                    </details>
                  )}
                  <blockquote lang="en">{c.content}</blockquote>
                  <a href={c.source} target="_blank" rel="noreferrer">
                    View Twilio documentation <ExternalLink size={14} />
                    <small>{c.source}</small>
                  </a>
                </div>
              )}
            </section>
          ))}
          {sources.some((c) => c.score != null) && (
            <p>
              The BGE score uses the sigmoid of the raw score. Older scores retain their original
              calculation. Relevance does not guarantee an accurate answer.
            </p>
          )}
        </div>
      )}
    </aside>
  );
}
