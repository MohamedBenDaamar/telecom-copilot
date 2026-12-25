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
    'Comparer deux codes',
    'Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ?',
  ],
  [
    Smartphone,
    'Téléphone injoignable',
    'Mon SMS échoue avec le code 30003. Que vérifier sur le téléphone du destinataire ?',
  ],
  [
    ShieldCheck,
    'Filtrage des messages',
    'Que signifie le code 30007 et comment vérifier si mon SMS a été filtré ?',
  ],
  [
    MessageSquareWarning,
    'Numéro de destination',
    'Comment distinguer les codes 30005 et 30006 pour un numéro de destination ?',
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
        `Que signifie le code ${d.code} et quelles vérifications sont documentées ?`,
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
            <Radio size={16} /> Livraison SMS
          </div>
          <h1>
            Quel incident
            <br />
            <em>analyser&nbsp;?</em>
          </h1>
        </div>
      </div>
      {children}
      {pages.length > 0 && (
        <div className="examples-label">
          <h2>Explorer · {incidents.length} fiches</h2>
          {pages.length > 4 && (
            <button
              className="rotate-examples"
              onClick={() => setPage((page + 1) % Math.ceil(pages.length / 4))}
            >
              <RefreshCw size={13} /> Autres exemples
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

const format = new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const percent = (score: number) => format.format(100 * score) + ' %';
export function Elapsed({ started }: { started: number }) {
  const [now, set] = useState(started);
  useEffect(() => {
    const timer = setInterval(() => set(performance.now()), 200);
    return () => clearInterval(timer);
  }, [started]);
  return <span className="tabular-nums">{((now - started) / 1000).toFixed(1).replace('.', ',')} s</span>;
}

export function Metrics({ turn }: { turn: Turn }) {
  const sources = turn.result.citations;
  const scores = sources.flatMap((s) => (s.score == null ? [] : [s.score]));
  return (
    <div className="metrics flex flex-wrap gap-x-5 gap-y-2">
      {turn.times && (
        <>
          <span title="Premier fragment public reçu par le navigateur">
            <Timer /> Premier jeton <b>{format.format(turn.times.first / 1000)} s</b>
          </span>
          <span title="De l’envoi à la réception de done">
            <Clock3 /> Total <b>{format.format(turn.times.total / 1000)} s</b>
          </span>
        </>
      )}
      {scores.length > 0 && (
        <span title="Pertinence moyenne des passages cités. Ce score ne mesure pas la justesse de la réponse.">
          <Gauge /> {sources.some((c) => c.ranking) ? 'Pertinence BGE' : 'Score historique'}{' '}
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
    <aside className="evidence" aria-label="Sources de la réponse">
      <div className="bar">
        <BookOpen size={18} />
        Sources <span className="count">{sources.length}</span>
        <button className="icon ml-auto" aria-label="Fermer les sources" onClick={close}>
          <X size={20} />
        </button>
      </div>
      {!sources.length ? (
        <p className="empty-source">Les passages cités apparaîtront ici après vérification de la réponse.</p>
      ) : (
        <div className="source-list">
          {sources.map((c) => (
            <section key={c.passage_id} className={selected === c ? 'selected' : ''}>
              <button className="source-head" onClick={() => show(c)} aria-expanded={selected === c}>
                <span className="flex gap-2 items-center">
                  <b className="citation">{c.citation_id}</b> Erreur {c.code}
                  <span className="ml-auto">{c.score == null ? 'Fiche' : percent(c.score)}</span>
                </span>
                <strong>{c.title}</strong>
                <span>{c.section}</span>
              </button>
              {selected === c && (
                <div className="source-body">
                  <div className="flex justify-between gap-2">
                    {c.score == null ? (
                      <span>Définition issue du catalogue · extrait original</span>
                    ) : (
                      <>
                        <span>{c.ranking ? 'Cross-Encoder · BGE' : 'Score historique'}</span>
                        <b>{percent(c.score)}</b>
                      </>
                    )}
                  </div>
                  {c.ranking && (
                    <details className="trace">
                      <summary>Classement · rang {c.ranking.rank}</summary>
                      <dl>
                        {Object.entries({
                          Dense: c.ranking.dense,
                          BM25: c.ranking.bm25,
                          RRF: c.ranking.rrf,
                          'BGE brut': c.ranking.logit,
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
                    Voir la fiche Twilio <ExternalLink size={14} />
                    <small>{c.source}</small>
                  </a>
                </div>
              )}
            </section>
          ))}
          {sources.some((c) => c.score != null) && (
            <p>
              Le score BGE est la sigmoïde du score brut. Les anciens scores conservent leur méthode
              d’origine. Il ne garantit pas l’exactitude de la réponse.
            </p>
          )}
        </div>
      )}
    </aside>
  );
}
