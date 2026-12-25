'use client';

import { useState } from 'react';

export type Incident = {code: string; title: string; source: string; content: string; category?: string; scope?: string; excerpt?: string; original_title?: string};
const normalize = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');

export default function Explorer({incidents}: {incidents: Incident[]}) {
  const [query, setQuery] = useState('');
  const [selected, select] = useState('');
  const [category, setCategory] = useState('');
  const categories: Record<string,string> = { destination:'Destination', filtrage:'Filtrage', expediteur:'Expéditeur', capacite:'Capacité', compte:'Compte', message:'Message' };
  const hits = incidents.filter(item =>
    (!category || item.category === category) && normalize([item.code, item.title, item.content, item.scope, item.original_title].join(' ')).includes(normalize(query.trim()))
  );
  const active = hits.find(item => item.code === selected) ?? hits[0];
  return (
    <section aria-label="Fiches de diagnostic">
      <div className="catalog-tools">
      <div className="search flex gap-3 items-center">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>
        </svg>
        <input type="search" value={query} onChange={e=>setQuery(e.target.value)}
          aria-label="Rechercher une fiche" placeholder="Code ou symptôme, par ex. 30007 ou filtered"/>
      </div>
      <select aria-label="Catégorie des fiches" value={category} onChange={e=>setCategory(e.target.value)}>
        <option value="">Toutes les catégories</option>
        {Object.entries(categories).map(([id,label])=><option key={id} value={id}>{label}</option>)}
      </select>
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
          <div className="eyebrow">CODE {active.code} · {active.scope}</div>
          <h2>{active.title}</h2>
          <p>{active.content}</p>
          {active.excerpt && <details key={active.code}><summary>Extrait original</summary>
            <blockquote lang="en">{active.excerpt}</blockquote></details>}
          <a href={active.source} target="_blank" rel="noreferrer">Consulter la fiche Twilio ↗</a>
          <small>Description originale · Documentation Twilio</small>
        </article> : <article><h2>Aucune fiche trouvée</h2>
          <p>Essayez un autre terme ou élargissez la catégorie.</p>
          <button onClick={()=>{setQuery('');setCategory('')}}>Effacer la recherche</button></article>}
      </div>
    </section>
  );
}
