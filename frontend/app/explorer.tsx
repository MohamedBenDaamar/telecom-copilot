'use client';

import { useState } from 'react';

export type Incident = {code: string; title: string; source: string; content: string};
const normalize = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');

export default function Explorer({incidents}: {incidents: Incident[]}) {
  const [query, setQuery] = useState('');
  const [selected, select] = useState('30007');
  const hits = incidents.filter(item =>
    normalize([item.code, item.title, item.content].join(' ')).includes(normalize(query.trim()))
  );
  const active = hits.find(item => item.code === selected) ?? hits[0];
  return (
    <section aria-label="Fiches de diagnostic">
      <div className="search flex gap-3 items-center">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>
        </svg>
        <input type="search" value={query} onChange={e=>setQuery(e.target.value)}
          aria-label="Rechercher une fiche" placeholder="Code ou symptôme, par ex. 30007 ou filtré"/>
      </div>
      <div className="panel grid md:grid-cols-[40%_1fr]">
        <div className="choices">
          <p className="eyebrow" aria-live="polite">{hits.length} {hits.length===1?'FICHE':'FICHES'} SUR {incidents.length}</p>
          {hits.map(item=>
            <button key={item.code} aria-pressed={item.code===active?.code} onClick={()=>select(item.code)}>
              <code>{item.code}</code><span>{item.title}</span><span aria-hidden="true">›</span>
            </button>)}
        </div>
        {active ? <article aria-live="polite">
          <div className="eyebrow">ERREUR {active.code}</div>
          <h2>{active.title}</h2>
          <p>{active.content}</p>
          <a href={active.source} target="_blank" rel="noreferrer">Consulter la fiche Twilio ↗</a>
          <small>Résumé en français · Exemple documentaire</small>
        </article> : <article><h2>Aucune fiche trouvée</h2>
          <p>Essayez un autre terme ou consultez les quatre exemples disponibles.</p>
          <button onClick={()=>setQuery('')}>Effacer la recherche</button></article>}
      </div>
    </section>
  );
}
