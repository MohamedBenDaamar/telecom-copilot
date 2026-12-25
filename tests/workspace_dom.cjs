// Offline interaction checks with jsdom 25 and the installed frontend dependencies.
const assert = require('node:assert/strict');
const { JSDOM } = require('jsdom');
const { createRequire } = require('node:module');
const fs = require('node:fs');
const app = createRequire(require.resolve('../frontend/package.json'));
const ts = app('typescript');
const { comparison, posts, outside } = require('../docs/benchmarks/m6-final/receipt.json');
const dom = new JSDOM('<div id="root"></div>', { url: 'http://127.0.0.1:3000', pretendToBeVisual: true });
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
  const result = requests.length === 1 ? comparison.result : outside;
  const ids = { session_id: body.session_id, request_id: crypto.randomUUID() };
  const frame = (type, value) => 'event: ' + type + '\ndata: ' + JSON.stringify(value) + '\n\n';
  return new Response(
    frame('status', { ...ids, phase: 'retrieving' }) +
      frame('sources', { sources: result.citations }) +
      frame('token', { text: result.answer }) +
      frame('done', { ...ids, status: result.status }),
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
        (comparison.times[key] / 1000).toLocaleString('fr-FR', {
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
      incidents: require('../data/raw/twilio_sample.json'),
    }),
  );
  await waitFor(() => $('.history-search input'));
  assert.equal(all('.starters button').length, 4);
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
  assert.equal($('textarea').value, posts[0].prompt);
  await click('.filter-toggle');
  await change($('.fields input'), '123');
  assert.ok($('.send').disabled);
  await click('.filters button');
  assert.ok(!$('.send').disabled);
  await click('.send');
  await waitFor(() => $('button.citation'));
  assert.equal(requests.length, 1);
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
  root.unmount();
  if (views.length) require('../scripts/preview_workspace.cjs')(views);
  console.log(
    'History search, all four starters, filters, streaming, sources, abstention and cancellation passed',
  );
}
test()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(() => window.close());
