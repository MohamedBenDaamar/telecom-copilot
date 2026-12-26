'use client';

import { useState } from 'react';

export type Incident = {code: string; title: string; source: string; content: string; category?: string; scope?: string; excerpt?: string; original_title?: string};
const normalize = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');

export default function Explorer({incidents}: {incidents: Incident[]}) {
  const [query, setQuery] = useState('');
  const [selected, select] = useState('');
  const [category, setCategory] = useState('');
  const categories: Record<string,string> = { destination:'Destination', filtrage:'Filtering', expediteur:'Sender', capacite:'Capacity', compte:'Account', message:'Message' };
  const hits = incidents.filter(item =>
    (!category || item.category === category) && normalize([item.code, item.title, item.content, item.scope, item.original_title].join(' ')).includes(normalize(query.trim()))
  );
  const active = hits.find(item => item.code === selected) ?? hits[0];
  return (
    <section aria-label="Error catalog">
      <div className="catalog-tools">
      <div className="search flex gap-3 items-center">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>
        </svg>
        <input type="search" value={query} onChange={e=>setQuery(e.target.value)}
          aria-label="Search errors" placeholder="Code or symptom, e.g. 30007 or filtered"/>
      </div>
      <select aria-label="Error category" value={category} onChange={e=>setCategory(e.target.value)}>
        <option value="">All categories</option>
        {Object.entries(categories).map(([id,label])=><option key={id} value={id}>{label}</option>)}
      </select>
      </div>
      <div className="panel grid md:grid-cols-[40%_1fr]">
        <div className="choices">
          <p className="eyebrow" aria-live="polite">{hits.length} {hits.length===1?'ERROR':'ERRORS'} OF {incidents.length}</p>
          {hits.map(item=>
            <button key={item.code} aria-pressed={item.code===active?.code} onClick={()=>select(item.code)}>
              <code>{item.code}</code><span>{item.title}</span><span aria-hidden="true">›</span>
            </button>)}
        </div>
        {active ? <article aria-live="polite">
          <div className="eyebrow">CODE {active.code} · {categories[active.scope ?? ''] ?? active.scope}</div>
          <h2>{active.title}</h2>
          <p>{active.content}</p>
          {active.excerpt && <details key={active.code}><summary>Original excerpt</summary>
            <blockquote lang="en">{active.excerpt}</blockquote></details>}
          <a href={active.source} target="_blank" rel="noreferrer">View Twilio documentation ↗</a>
          <small>Original description · Twilio documentation</small>
        </article> : <article><h2>No matching errors</h2>
          <p>Try another search term or a broader category.</p>
          <button onClick={()=>{setQuery('');setCategory('')}}>Clear search</button></article>}
      </div>
    </section>
  );
}
