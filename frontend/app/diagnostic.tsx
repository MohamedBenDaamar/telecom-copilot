import {
  ArrowUpRight,
  GitCompareArrows,
  ShieldCheck,
  Smartphone,
  MessageSquareWarning,
  RadioTower,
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
    'Comment distinguer un numéro inconnu d’une ligne qui ne peut pas recevoir de SMS ?',
  ],
] as const;

export function Welcome({ choose }: { choose: (value: string) => void }) {
  return (
    <div className="welcome">
      <div className="signal" aria-hidden="true">
        <svg viewBox="0 0 560 104" fill="none">
          <defs>
            <linearGradient id="fade">
              <stop stopColor="#478aff" stopOpacity="0" />
              <stop offset=".3" stopColor="#478aff" />
              <stop offset=".7" stopColor="#478aff" />
              <stop offset="1" stopColor="#478aff" stopOpacity="0" />
            </linearGradient>
            <pattern width="12" height="12" patternUnits="userSpaceOnUse" id="dots">
              <circle cx="6" cy="6" r="1" fill="#699eee" />
            </pattern>
          </defs>
          <rect width="560" height="104" fill="url(#dots)" opacity=".28" />
          {Array.from({ length: 12 }, (_, i) => (
            <path
              key={i}
              d={
                'M0 54 Q54 ' +
                (44 + i * 2) +
                ' 89 54 T157 54 Q193 ' +
                (6 + i * 5) +
                ' 226 54 T307 54 Q355 ' +
                (109 - i * 6) +
                ' 395 54 T472 54 Q512 ' +
                (40 + i * 2) +
                ' 560 54'
              }
              stroke="url(#fade)"
              strokeWidth=".9"
              opacity=".41"
            />
          ))}
        </svg>
        <div>
          <RadioTower size={36} strokeWidth={1.65} />
        </div>
      </div>
      <h1>Quel incident souhaitez‑vous analyser&nbsp;?</h1>
      <p>Décrivez un problème de livraison SMS ou indiquez un code d’erreur Twilio.</p>
      <div className="starters grid sm:grid-cols-2">
        {starters.map(([Icon, label, prompt]) => (
          <button key={label} onClick={() => choose(prompt)}>
            <span className="flex gap-3 items-center">
              <i>
                <Icon size={18} />
              </i>
              <strong>{label}</strong>
              <ArrowUpRight className="ml-auto" size={17} />
            </span>
            <span>{prompt}</span>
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
  const score = sources.reduce((total, s) => total + s.score, 0) / sources.length;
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
      {sources.length > 0 && (
        <span title="Moyenne des scores de recherche normalisés des passages cités">
          <Gauge /> Score moyen <b>{percent(score)}</b>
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
        <p className="empty-source">
          Les passages cités apparaîtront ici après vérification de la réponse.
        </p>
      ) : (
        <div className="source-list">
          {sources.map((c) => (
            <section key={c.passage_id} className={selected === c ? 'selected' : ''}>
              <button className="source-head" onClick={() => show(c)} aria-expanded={selected === c}>
                <span className="flex gap-2 items-center">
                  <b className="citation">{c.citation_id}</b> Erreur {c.code}
                  <span className="ml-auto">{percent(c.score)}</span>
                </span>
                <strong>{c.title}</strong>
                <span>{c.section}</span>
              </button>
              {selected === c && (
                <div className="source-body">
                  <div className="flex justify-between gap-2">
                    <span>Score de recherche</span>
                    <b>{percent(c.score)}</b>
                  </div>
                  <blockquote lang="en">{c.content}</blockquote>
                  <a href={c.source} target="_blank" rel="noreferrer">
                    Voir la fiche Twilio <ExternalLink size={14} />
                    <small>{c.source}</small>
                  </a>
                </div>
              )}
            </section>
          ))}
          <p>
            Le score mesure le classement du passage dans la recherche hybride. Il ne garantit pas
            l’exactitude de la réponse.
          </p>
        </div>
      )}
    </aside>
  );
}
