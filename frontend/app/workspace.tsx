'use client';

import { useState, useRef, useEffect } from 'react';
import {
  Activity,
  Moon,
  Sun,
  Pencil,
  ArrowUp,
  BookOpen,
  BookOpenText,
  ChevronDown,
  CircleAlert,
  ExternalLink,
  Search,
  ShieldCheck,
  Layers,
  LoaderCircle,
  MessageSquare,
  MessagesSquare,
  PanelLeft,
  Plus,
  RadioTower,
  SlidersHorizontal,
  Square,
  Trash2,
  X,
} from 'lucide-react';
import WebAnswer from './web-answer';
import Explorer, { type Incident } from './explorer';
import { useChat, phases, type Options, type Turn, type Citation } from './use-chat';
import { Welcome, CitedText, Elapsed, Metrics, Evidence } from './diagnostic';

type Props = {
  webEnabled?: boolean;
  api: string;
  health: { postgres: boolean; qdrant: boolean; worker?: boolean; index?: boolean } | null;
  incidents: Incident[];
};
const defaults: Options = { top_k: 5, category: '', code: '' };
const categories = {
  destination: 'Destination',
  filtrage: 'Filtering',
  expediteur: 'Sender',
  capacite: 'Capacity',
  compte: 'Account',
  message: 'Message',
};

function reasonFor(turn: Turn) {
  switch (turn.result.abstention_reason) {
    case 'outside_scope':
      return 'I can help with SMS delivery issues.';
    case 'missing_supported_check':
    case 'missing_initial_check':
      return 'I couldn’t verify a troubleshooting step for this request.';
    case 'generator_abstained':
      return 'I couldn’t determine the cause. Please share the error code or status from the delivery log.';
    case 'unsupported_claim':
    case 'unsupported_segment_diagnosis':
      return 'The sources do not confirm this explanation.';
    case 'incomplete_codes':
    case 'incomplete_comparison':
      return 'The comparison is incomplete. Try asking about each code separately.';
    default:
      return 'Insufficient evidence';
  }
}

export default function Workspace({ api, webEnabled, health: initialHealth, incidents }: Props) {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    try {
      setDark(localStorage.getItem('telecom.theme') === 'dark');
    } catch {}
  }, []);
  const [health, setHealth] = useState(initialHealth);
  useEffect(() => {
    let closed = false;
    async function refresh() {
      if (document.hidden) return;
      try {
        const response = await fetch(api + '/api/v1/services', {
          cache: 'no-store',
          signal: AbortSignal.timeout(3500),
        });
        const next = response.ok ? await response.json() : null;
        if (!closed) setHealth(next);
      } catch {
        if (!closed) setHealth(null);
      }
    }
    const timer = window.setInterval(refresh, 30000);
    document.addEventListener('visibilitychange', refresh);
    void refresh();
    return () => {
      closed = true;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', refresh);
    };
  }, [api]);
  const {
    sessions,
    rename,
    active,
    select,
    turns,
    pending,
    restoring,
    send,
    forget,
    message,
    attempt,
    stop,
    storageUnavailable,
  } = useChat(api);
  const [query, setQuery] = useState('');
  const visibleSessions = sessions.filter((s) =>
    s.title.toLocaleLowerCase('fr').includes(query.trim().toLocaleLowerCase('fr')),
  );
  const [draft, setDraft] = useState('');
  const [settings, setSettings] = useState(defaults);
  const [filters, setFilters] = useState(false);
  const [drawer, setDrawer] = useState(false);
  const [compact, setCompact] = useState(false);
  const [panel, setPanel] = useState<{ turn?: Turn; source?: Citation } | null>(null);
  const [services, setServices] = useState(false);
  const explorer = useRef<HTMLDialogElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const scroll = useRef<HTMLDivElement>(null);
  const invalid = settings.code !== '' && !/^3\d{4}$/.test(settings.code);
  const busy = !!pending || restoring;
  const last = turns[turns.length - 1];
  useEffect(() => {
    const params = last?.parameters;
    if (params)
      setSettings({
        top_k: params.top_k,
        code: params.filters.code ?? '',
        category: params.filters.category ?? '',
      });
  }, [last]);
  const route = last?.result.route;
  const remaining =
    route?.tool === 'catalogue' && route.cursor != null
      ? incidents.filter(
          (d) =>
            (!route.category || route.category === d.category) &&
            (!last.parameters?.filters.code || d.code === last.parameters.filters.code),
        ).length - route.cursor
      : 0;
  // Only an explicit citation click pins a historical turn.
  const welcome = !restoring && !last && !pending && !message;
  const sources = panel?.turn?.result.citations ?? pending?.citations ?? last?.result.citations ?? [];
  useEffect(() => {
    setPanel((current) => (current ? { source: last?.result.citations[0] } : null));
  }, [last]);
  const states = [
    ['API', !!health],
    ['PostgreSQL', health?.postgres],
    ['Qdrant', health?.qdrant],
    ...(health?.index === undefined ? [] : [['SMS index', health.index] as const]),
    ...(health?.worker === undefined ? [] : [['Local model', health.worker] as const]),
  ] as const;
  const ready = states.every(([, ok]) => ok);
  function openSession(id: string) {
    setDraft('');
    setQuery('');
    setDrawer(false);
    setPanel(null);
    setFilters(false);
    setServices(false);
    setSettings(defaults);
    void select(id);
  }
  function choose(value: string) {
    setDraft(value);
    input.current?.focus();
    input.current?.scrollIntoView({ block: 'nearest' });
  }
  function show(turn: Turn, source?: Citation) {
    setPanel({ turn, source: source ?? turn.result.citations[0] });
    setDrawer(false);
    setFilters(false);
  }
  useEffect(() => {
    const el = scroll.current;
    if (el) el.scrollTop = welcome ? 0 : el.scrollHeight;
  }, [turns, pending?.phase, message, welcome]);
  useEffect(() => {
    const el = input.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = Math.min(el.scrollHeight, 126) + 'px';
    }
  }, [draft, welcome]);
  useEffect(() => {
    const escape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setPanel(null);
        setFilters(false);
        setDrawer(false);
        setServices(false);
        setQuery('');
      }
    };
    window.addEventListener('keydown', escape);
    return () => window.removeEventListener('keydown', escape);
  }, []);
  useEffect(() => {
    if (panel?.source) document.querySelector('.source-list .selected')?.scrollIntoView({ block: 'nearest' });
  }, [panel]);

  useEffect(() => {
    if (filters && welcome) input.current?.closest('form')?.scrollIntoView({ block: 'nearest' });
  }, [filters, welcome]);
  const composer = (
    <div className="compose-wrap">
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          if (!draft.trim() || busy || invalid) return;
          void send(draft.trim(), settings);
          setDraft('');
          setFilters(false);
          setPanel(null);
        }}
      >
        {filters && (
          <div className="filters">
            <div className="flex items-center justify-between">
              <strong>Search settings</strong>
              <button type="button" onClick={() => setSettings(defaults)}>
                Reset
              </button>
            </div>
            <div className="fields">
              <label>
                Passages (top_k)
                <select
                  value={settings.top_k}
                  onChange={(e) => setSettings({ ...settings, top_k: Number(e.target.value) })}
                >
                  {Array.from({ length: 20 }, (_, i) => (
                    <option key={i}>{i + 1}</option>
                  ))}
                </select>
              </label>
              <label>
                Category
                <select
                  value={settings.category}
                  onChange={(e) => setSettings({ ...settings, category: e.target.value })}
                >
                  <option value="">All</option>
                  {Object.entries(categories).map(([key, label]) => (
                    <option value={key} key={key}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Twilio code
                <input
                  value={settings.code}
                  placeholder="e.g. 30003"
                  maxLength={5}
                  inputMode="numeric"
                  aria-invalid={invalid}
                  onChange={(e) => setSettings({ ...settings, code: e.target.value })}
                />
              </label>
            </div>
            {invalid && <p role="alert">Enter five digits starting with 3.</p>}
          </div>
        )}
        <textarea
          ref={input}
          rows={1}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              e.currentTarget.form?.requestSubmit();
            }
          }}
          maxLength={2000}
          aria-label="Your question"
          placeholder="Describe the issue or enter a Twilio error code…"
        />
        <div className="tools flex items-center">
          <button
            type="button"
            className="filter-toggle"
            aria-expanded={filters}
            disabled={busy}
            onClick={() => setFilters(!filters)}
          >
            <SlidersHorizontal size={15} />
            Filters{(settings.code || settings.category) && ' •'}
            <ChevronDown size={14} />
          </button>
          <span className="top truncate" title="Maximum number of retrieved passages">
            {settings.top_k} passage{settings.top_k > 1 ? 's' : ''}
            {settings.category ? ' · ' + categories[settings.category as keyof typeof categories] : ''}
            {settings.code ? ' · ' + settings.code : ''}
          </span>
          {pending ? (
            <button type="button" className="stop ml-auto" onClick={stop}>
              <Square size={13} fill="currentColor" />
              Stop
            </button>
          ) : (
            <button
              className="send ml-auto"
              type="submit"
              aria-label="Send"
              disabled={!draft.trim() || busy || invalid}
            >
              <ArrowUp size={22} />
            </button>
          )}
        </div>
      </form>
      <p className="hint">
        <ShieldCheck size={14} aria-hidden="true" />
        {storageUnavailable
          ? 'Local storage is unavailable. You won’t be able to restore your history on this device.'
          : 'Avoid sharing phone numbers or personal details.'}
      </p>
    </div>
  );
  return (
    <div
      data-theme={dark ? 'dark' : 'light'}
      className={
        'shell ' + (compact ? 'compact ' : '') + (drawer ? 'drawer ' : '') + (panel ? 'has-sources' : '')
      }
    >
      <button
        className="scrim"
        aria-label="Close panel"
        onClick={() => {
          setDrawer(false);
          setPanel(null);
        }}
      />
      <aside className="sidebar" aria-label="Conversations">
        <div className="brand flex items-center">
          <svg className="mark" width="36" height="36" viewBox="0 0 36 36" fill="none" aria-hidden="true">
            <g strokeWidth="4.6" strokeLinecap="round">
              <path d="M4 21 L7 13" stroke="#ffb49a" />
              <path d="M10 27 L17 7" stroke="#ddd6ff" />
              <path d="M18 29 L25 9" stroke="#b4a1ff" />
              <path d="M28 23 L31 15" stroke="#8f73fa" />
            </g>
          </svg>
          <span>
            Telecom<span>Copilot</span>
          </span>
          <button
            className="icon ml-auto md:hidden"
            aria-label="Close menu"
            onClick={() => setDrawer(false)}
          >
            <X size={18} />
          </button>
        </div>
        <button
          className="new"
          disabled={busy}
          onClick={() => {
            openSession('');
            requestAnimationFrame(() => input.current?.focus());
          }}
        >
          <Plus size={19} />
          New conversation
        </button>
        <div className="recents">
          <h2>
            History <span>{sessions.length}</span>
          </h2>
          {sessions.length > 0 && (
            <label className="history-search">
              <Search size={15} />
              <input
                type="search"
                aria-label="Search conversations"
                placeholder="Search…"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
            </label>
          )}
          {sessions.length === 0 ? (
            <p>Your conversations will appear here.</p>
          ) : !visibleSessions.length ? (
            <p>No conversations found.</p>
          ) : (
            visibleSessions.map((s) => (
              <button
                key={s.id}
                disabled={busy}
                title={s.title}
                onClick={() => openSession(s.id)}
                aria-current={active === s.id}
              >
                <MessageSquare size={16} />
                <span className="truncate">{s.title}</span>
              </button>
            ))
          )}
        </div>
        <div className="resources">
          {active && (
            <button disabled={busy} onClick={rename}>
              <Pencil size={16} /> Rename
            </button>
          )}
          {active && (
            <button
              className="forget"
              disabled={busy}
              onClick={async () => {
                if (await forget()) {
                  setDraft('');
                  setPanel(null);
                  setSettings(defaults);
                  setFilters(false);
                  setQuery('');
                  setDrawer(false);
                }
              }}
            >
              <Trash2 size={17} /> Delete conversation
            </button>
          )}
          <button
            onClick={() => {
              setDrawer(false);
              explorer.current?.showModal();
            }}
          >
            <BookOpenText size={18} />
            Twilio errors
          </button>
          <a className="docs" href={api + '/docs'} target="_blank" rel="noreferrer">
            <Layers size={18} />
            API documentation <ExternalLink className="ml-auto" size={14} />
          </a>
        </div>
        <div className="services">
          <div hidden={!services} className="service-list">
            {states.map(([name, ok]) => (
              <span key={name} data-service={name} data-ready={String(ok)}>
                {name}
                <b>{ok === undefined ? 'Unknown' : ok ? 'Available' : 'Unavailable'}</b>
              </span>
            ))}
            <a
              href="/"
              onClick={(e) => {
                if (busy) e.preventDefault();
              }}
            >
              Refresh
            </a>
          </div>
          <button aria-expanded={services} onClick={() => setServices(!services)}>
            <i className={ready ? 'ok' : ''} />
            {ready ? (health?.worker ? 'Services online' : 'API and databases online') : 'Limited service'}
            <ChevronDown className="ml-auto" size={16} />
          </button>
        </div>
      </aside>
      <main>
        <header className="bar">
          <button
            className="icon"
            aria-label="Conversation menu"
            onClick={() => {
              if (matchMedia('(max-width: 767px)').matches) {
                setDrawer(true);
                setPanel(null);
              } else setCompact(!compact);
            }}
          >
            <PanelLeft size={19} />
          </button>
          <span className="divider" />
          <MessagesSquare size={19} className="hidden sm:block" />
          SMS diagnostics
          <button
            className="icon theme ml-auto"
            aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
            onClick={() => {
              setDark(!dark);
              try {
                localStorage.setItem('telecom.theme', dark ? 'light' : 'dark');
              } catch {}
            }}
          >
            {dark ? <Sun size={17} /> : <Moon size={17} />}
          </button>
          <button
            className="sources-btn"
            aria-expanded={!!panel}
            onClick={() => (panel ? setPanel(null) : setPanel({ source: sources[0] }))}
          >
            <BookOpen size={16} />
            Sources
            <span className="count">{sources.length}</span>
          </button>
        </header>
        <div className={welcome ? 'feed home' : 'feed'} ref={scroll}>
          {restoring ? (
            <p className="m-auto text-slate-500">Loading…</p>
          ) : welcome ? (
            <Welcome incidents={incidents} choose={choose}>
              {composer}
            </Welcome>
          ) : (
            <div className="thread">
              {turns.map((turn) => (
                <section key={turn.request_id} data-turn={turn.request_id}>
                  <div className="question">{turn.prompt}</div>
                  <div className="assistant">
                    <RadioTower size={18} />
                    TelecomCopilot
                  </div>
                  {turn.result.status === 'abstained' && <p className="notice">{reasonFor(turn)}</p>}
                  {turn.result.status === 'partial' && (
                    <p className="notice">Partial answer · {turn.result.notice}</p>
                  )}
                  {turn.result.route?.tool === 'catalogue' && (
                    <p className="catalog-caption">
                      {turn.result.route.category
                        ? categories[turn.result.route.category as keyof typeof categories]
                        : 'SMS catalog'}
                      {' · '}
                      {turn.result.citations.length} {turn.result.citations.length === 1 ? 'entry' : 'entries'}
                    </p>
                  )}
                  <CitedText
                    text={turn.result.answer}
                    sources={turn.result.citations}
                    open={(source) => show(turn, source)}
                  />
                  {webEnabled && turn.result.route?.tool === 'outside' && (
                    <WebAnswer api={api} session={active} turn={turn} />
                  )}
                  <div className="result-foot">
                    {turn.result.citations.length > 0 && (
                      <button onClick={() => show(turn)}>
                        <BookOpen size={15} />
                        {turn.result.citations.length} source
                        {turn.result.citations.length > 1 ? 's' : ''}
                      </button>
                    )}
                    {!!turn.result.route?.missing?.length && (
                      <a
                        className="dictionary"
                        href="https://www.twilio.com/docs/api/errors"
                        target="_blank"
                        rel="noreferrer"
                      >
                        Twilio error dictionary <ExternalLink size={14} />
                      </a>
                    )}
                    {turn === last && route?.reason === 'filter' && (
                      <button
                        disabled={busy}
                        onClick={() => {
                          setSettings(defaults);
                          choose(turn.prompt);
                        }}
                      >
                        Clear filters and try again
                      </button>
                    )}
                    {turn === last && route?.reason === 'budget' && (
                      <button
                        disabled={busy}
                        onClick={() => {
                          setFilters(true);
                          choose(turn.prompt);
                        }}
                      >
                        Adjust the passage count
                      </button>
                    )}
                    {turn === last && remaining > 0 && (
                      <button
                        disabled={busy || invalid}
                        className="next-page"
                        onClick={() => {
                          setPanel(null);
                          void send('Show the next page of the catalog.', settings);
                        }}
                      >
                        Next page · {remaining} remaining
                      </button>
                    )}
                    {['help', 'catalogue'].includes(turn.result.route?.tool ?? '') && (
                      <button onClick={() => explorer.current?.showModal()}>
                        <BookOpenText size={16} /> Browse all {incidents.length} errors
                      </button>
                    )}
                    <Metrics turn={turn} />
                  </div>
                </section>
              ))}
              {pending && (
                <section>
                  <div className="question">{pending.prompt}</div>
                  <div className="assistant">
                    <RadioTower size={18} />
                    TelecomCopilot
                  </div>
                  {pending.answer ? (
                    <div className="draft" aria-live="off">
                      <div role="status">
                        <LoaderCircle className="animate-spin" size={15} />
                        Draft · checking sources
                      </div>
                      <p>{pending.answer}</p>
                    </div>
                  ) : (
                    <>
                      <div
                        className="progress"
                        role="status"
                        data-phase={pending.phase}
                        data-request={pending.request}
                      >
                        <LoaderCircle className="animate-spin" size={18} />
                        {phases[pending.phase]}
                        <Elapsed started={pending.started} />
                      </div>
                      <p className="note">Citations will appear after verification.</p>
                    </>
                  )}
                </section>
              )}
              {message && attempt && <div className="question">{attempt}</div>}
              {message && (
                <div role="alert" className="feedback">
                  <CircleAlert size={18} />
                  {message}
                </div>
              )}
            </div>
          )}
        </div>
        {!welcome && composer}
      </main>
      {panel && (
        <Evidence
          sources={sources}
          selected={panel.source}
          show={(source) => setPanel({ ...panel, source: source === panel.source ? undefined : source })}
          close={() => setPanel(null)}
        />
      )}
      <dialog ref={explorer} aria-label="Twilio errors">
        <div className="bar">
          <Activity size={18} />
          Twilio errors
          <button
            className="icon ml-auto"
            aria-label="Close error catalog"
            onClick={() => explorer.current?.close()}
          >
            <X size={20} />
          </button>
        </div>
        {incidents.length ? (
          <Explorer incidents={incidents} />
        ) : (
          <p className="p-6">Error catalog unavailable. Refresh the page.</p>
        )}
      </dialog>
    </div>
  );
}
