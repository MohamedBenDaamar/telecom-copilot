// Offline interaction checks with jsdom 25 and the installed frontend dependencies.
const assert = require('node:assert/strict');
const { JSDOM } = require('jsdom');
const { createRequire } = require('node:module');
const fs = require('node:fs');
const app = createRequire(require.resolve('../frontend/package.json'));
const ts = app('typescript');
const { comparison, posts, outside } = require('../docs/benchmarks/m6-final/receipt.json');
const dom = new JSDOM('<div id="root"></div>', {
  url: 'http://127.0.0.1:3000',
  pretendToBeVisual: true,
});
const { window } = dom;
global.window = window;
global.document = window.document;
global.localStorage = window.localStorage;
global.matchMedia = () => ({ matches: false });
global.requestAnimationFrame = window.requestAnimationFrame.bind(window);
window.HTMLElement.prototype.scrollIntoView = () => {};
const React = app('react');
const { createRoot } = app('react-dom/client');
for (const ext of ['.ts', '.tsx']) {
  require.extensions[ext] = (module, path) => {
    const src = fs.readFileSync(path, 'utf8');
    module._compile(
      ts.transpileModule(src, {
        fileName: path,
        compilerOptions: {
          module: ts.ModuleKind.CommonJS,
          jsx: ts.JsxEmit.ReactJSX,
          esModuleInterop: true,
          target: ts.ScriptTarget.ES2022,
        },
      }).outputText,
      path,
    );
  };
}
const Workspace = app('./app/workspace.tsx').default;
const $ = (s) => document.querySelector(s);
const all = (s) => Array.from(document.querySelectorAll(s));
const tick = () => new Promise((r) => setTimeout(r, 0));
async function waitFor(fn) {
  for (let i = 0; i < 100; i++) {
    if (fn()) return;
    await new Promise((r) => setTimeout(r, 10));
  }
  assert.fail(String(fn));
}
async function click(el) {
  (typeof el === 'string' ? $(el) : el).click();
  await tick();
}
async function change(el, value) {
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, value);
  el.dispatchEvent(new window.Event('input', { bubbles: true }));
  await tick();
}
const requests = [];
const { execFileSync } = require('node:child_process');
const { cards, replies } = JSON.parse(
  execFileSync(
    process.env.PYTHON || 'python3',
    [
      '-c',
      `
import json
from app.catalogue import catalogue
from app.schemas.chat import ChatRequest, tool_result
from app.dialogue import Plan, resolve, Memory
page=resolve(ChatRequest(prompt="Fiches"),Plan(tool="catalogue"),[])
next_page=resolve(ChatRequest(prompt="Suite"),Plan(tool="next"),[Memory(prompt="Fiches",codes=page.codes,cursor=page.cursor)])
routes=[resolve(ChatRequest(prompt="444"),Plan(tool="lookup"),[]),resolve(ChatRequest(prompt="30003 vs 444"),Plan(tool="lookup"),[]),page,next_page]
print(json.dumps(dict(cards=list(catalogue().values()),replies=[tool_result(r,0,"444 absent du catalogue" if r.missing else None).model_dump(mode="json") for r in routes])))
`,
    ],
    { encoding: 'utf8' },
  ),
);
let deleted = '';
global.fetch = async (url, init) => {
  if (url.endsWith('/services')) return Response.json({ postgres: true, qdrant: true, worker: false });
  if (init.method === 'DELETE') {
    deleted = url;
    return new Response(null, { status: 204 });
  }
  if (url.endsWith('/history'))
    return Response.json([
      {
        request_id: 'archive',
        prompt: 'Fiches',
        result: replies[2],
        parameters: { top_k: 7, filters: { category: 'destination', code: '30003' } },
      },
    ]);
  throw Error('unexpected request');
};
let aborted = false;
window.fetch = async (url, init) => {
  const body = JSON.parse(init.body);
  requests.push(body);
  if (requests.length === 3)
    return new Promise((_, reject) =>
      init.signal.addEventListener('abort', () => {
        aborted = true;
        reject(Error('abort'));
      }),
    );
  const result =
    requests.length === 1
      ? comparison.result
      : requests.length === 2
        ? outside
        : replies[requests.length - 4];
  const ids = { session_id: body.session_id, request_id: crypto.randomUUID() };
  const frame = (type, value) => 'event: ' + type + '\ndata: ' + JSON.stringify(value) + '\n\n';
  return new Response(
    frame('status', { ...ids, phase: requests.length > 3 ? 'planning' : 'retrieving' }) +
      (requests.length===1 ? frame('status',{...ids,phase:'reranking'}) +
        frame('token',{text:'Unverified draft',provisional:true}) : '') +
      frame('sources', { sources: result.citations }) +
      frame(requests.length===1?'correction':'token', { text: result.answer }) +
      frame('done', {
        ...ids,
        answer: result.answer,
        status: result.status,
        route: result.route,
        notice: result.notice,
        prompt: requests.length > 3 ? '⟨masqué⟩' : body.prompt,
      }),
    { headers: { 'content-type': 'text/event-stream' } },
  );
};
const views = [];
function snapshot() {
  if (!process.argv.includes('--preview')) return;
  const clone = $('.shell').cloneNode(true);
  // Reuse real browser durations, never the near-zero timings of the mock transport.
  const metrics = clone.querySelectorAll('.metrics b');
  if (metrics.length) {
    for (const [i, key] of ['first', 'total'].entries()) {
      metrics[i].textContent =
        (comparison.times[key] / 1000).toLocaleString('en-US', {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        }) + ' s';
    }
  }
  clone.querySelectorAll('[data-turn]').forEach((s) => s.removeAttribute('data-turn'));
  clone.querySelectorAll('a').forEach((a) => a.removeAttribute('href'));
  views.push(clone.outerHTML);
}
async function test() {
  localStorage.setItem(
    'telecom.sessions.v1',
    JSON.stringify([{ id: posts[0].session_id, title: posts[0].prompt }]),
  );
  const root = createRoot($('#root'));
  root.render(
    React.createElement(Workspace, {
      api: 'http://127.0.0.1:8000',
      health: { postgres: true, qdrant: true, worker: true },
      incidents: cards,
    }),
  );
  await waitFor(() => $('.history-search input'));
  assert.equal(all('.starters button').length, 4);
  assert.equal(all('.choices button').length, 34);
  assert.equal($('[data-service="Local model"]').dataset.ready, 'false');
  await click('.theme');
  assert.equal($('.shell').dataset.theme,'dark');
  await click('.theme');
  await click('.rotate-examples');
  assert.ok($('.starters button').textContent.includes('30001'));
  for(let page=1;page<10;page++) await click('.rotate-examples');
  await change($('.catalog-tools input'), '30007');
  assert.equal(all('.choices button').length, 1);
  assert.ok($('.choices button').textContent.includes('30007'));
  await change($('.catalog-tools input'), '99999');
  assert.equal(all('.choices button').length, 0);
  await click('.panel article button');
  assert.equal(all('.choices button').length, 34);
  snapshot();
  await change($('.history-search input'), '30007');
  assert.equal(all('.recents button').length, 1);
  await change($('.history-search input'), 'absent');
  assert.equal(all('.recents button').length, 0);
  await change($('.history-search input'), '');
  for (const i of [1, 2, 3, 0]) {
    await click(all('.starters button')[i]);
    assert.ok($('textarea').value.includes(['30007', '30003', '30007', '30005'][i]));
  }
  assert.equal($('textarea').value, 'How do errors 30003 and 30007 differ, and what should I check for each one?');
  await click('.filter-toggle');
  await change($('.fields input'), '123');
  assert.ok($('.send').disabled);
  await click('.filters button');
  assert.ok(!$('.send').disabled);
  await click('.send');
  await waitFor(() => $('button.citation'));
  assert.equal(requests.length, 1);
  assert.ok(!$(".shell").textContent.includes("Unverified draft"));
  assert.equal(requests[0].top_k, 5);
  snapshot();
  await click('button.citation');
  assert.equal(all('.source-list section').length, 4);
  assert.ok($('.source-body blockquote').textContent);
  snapshot();
  await change($('textarea'), posts[2].prompt);
  await click('.send');
  await waitFor(() => $('.notice'));
  await click('.sources-btn');
  assert.equal(all('.source-list section').length, 0);
  await click('button.citation');
  assert.equal(all('.source-list section').length, 4);
  await click('.new');
  await waitFor(() => $('.starters'));
  await click('.starters button');
  await click('.send');
  await waitFor(() => $('.stop'));
  await click('.stop');
  await waitFor(() => $('.feedback'));
  assert.ok(aborted);
  assert.equal(requests.length, 3);
  await click('.new');
  await waitFor(() => $('.starters'));
  for (const prompt of ['444 private@example.com', '30003 vs 444', 'Fiches']) {
    const before = all('[data-turn]').length;
    await change($('textarea'), prompt);
    await click('.send');
    await waitFor(() => all('[data-turn]').length === before + 1);
  }
  assert.equal(all('.notice').length, 1);
  assert.ok($('.notice').textContent.includes('444'));
  assert.equal(all('.dictionary').length, 2);
  assert.equal(all('.metrics svg.lucide-gauge').length, 0);
  assert.ok(!localStorage.getItem('telecom.sessions.v1').includes('private'));
  await click('.next-page');
  await waitFor(() => all('[data-turn]').length === 4);
  assert.equal(all('button.citation').length, 11);
  await click('button.citation');
  assert.ok($('.source-body').textContent.includes('original excerpt'));
  assert.ok(!$('.shell').textContent.includes('NaN'));
  const current = requests.at(-1).session_id;
  window.confirm = () => false;
  await click('.forget');
  assert.equal(deleted, '');
  window.confirm = () => true;
  await click('.forget');
  await waitFor(() => $('.starters'));
  assert.ok(deleted.endsWith(current));
  assert.ok(!localStorage.getItem('telecom.sessions.v1').includes(current));
  await click('.recents button');
  await waitFor(() => $('.catalog-caption'));
  await click('.filter-toggle');
  assert.equal($('.fields input').value, '30003');
  assert.deepEqual(all('.fields select').map((el) => el.value), ['7', 'destination']);
  assert.equal($('.web-answer'), null);
  const WebAnswer = app('./app/web-answer.tsx').default;
  let outbound = 0;
  const turn = { request_id: 'external-id', prompt: 'Une question générale' };
  global.fetch = async (url, init) => {
    outbound++;
    assert.equal(url, '/api/v1/web');
    assert.deepEqual(JSON.parse(init.body), { session_id: 'sample', request_id: turn.request_id, question: turn.prompt });
    return Response.json({ answer: 'Réponse de test', searched_at: '2026-12-25T12:00:00Z',
      sources: [{title: 'Site de test', url: 'https://example.org/', excerpt: 'Extrait'}] });
  };
  root.render(React.createElement(WebAnswer, {api: '', session: 'sample', turn}));
  await waitFor(() => $('.web-answer button'));
  assert.equal(outbound, 0);
  await click('.web-answer button');
  await waitFor(() => $('.web-answer a'));
  assert.equal(outbound, 1);
  assert.equal($('.web-answer a').href, 'https://example.org/');
  assert.ok($('.web-answer').textContent.includes('Réponse de test'));
  root.unmount();
  if (views.length) require('../scripts/preview_workspace.cjs')(views);
  console.log(
    'History search, all four starters, filters, streaming, sources, abstention and cancellation passed. Verified 34 cards, guidance, partial answers, pagination, deletion, privacy and restored filters.',
  );
}
test()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(() => window.close());
