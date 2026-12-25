// Offline display checks with jsdom 25. No browser profile or saved review is required.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { JSDOM } = require('jsdom');
const data = require('../docs/review/M4-revue-web.json');
const { window: w } = new JSDOM(fs.readFileSync('docs/review/Evaluer-Web.html', 'utf8'), {
  runScripts: 'dangerously',
  beforeParse(win) {
    win.scrollTo = () => {};
  },
});
const $ = (id) => w.document.getElementById(id);
const visible = () => [...w.document.querySelectorAll('article:not([hidden])')];
for (const row of data.cases) {
  assert.equal(visible().length, 1);
  const el = visible()[0];
  assert.equal(el.id, row.id);
  assert.equal(el.dataset.decision, row.decision);
  assert.equal(el.querySelector('h2').textContent, row.question);
  const box = el.querySelector('textarea');
  assert.equal(box.value, row.reference);
  assert.ok(box.readOnly);
  assert.equal(el.querySelector('.reason p').textContent, row.reason);
  assert.equal(el.querySelector('.change p')?.textContent ?? null, row.suggested_question);
  const links = new Set([...el.querySelectorAll('a')].map((a) => a.href));
  assert.deepEqual(links, new Set(row.answerable ? row.sources : [data.scope_url]));
  $('next').click();
}
assert.ok($('next').disabled);
$('filter').value = 'REVISE';
$('filter').dispatchEvent(new w.Event('change'));
$('all').click();
assert.deepEqual(
  visible().map((c) => c.id),
  ['SMS-06', 'SMS-13', 'SMS-15'],
);
$('query').value = '30003';
$('query').dispatchEvent(new w.Event('input'));
assert.deepEqual(
  visible().map((c) => c.id),
  ['SMS-13'],
);
$('filter').value = 'REJECTED';
$('filter').dispatchEvent(new w.Event('change'));
assert.equal(visible().length, 0);
assert.equal($('empty').hidden, false);
w.close();
console.log('All 30 reference fields, verdicts, reasons, links, corrections and filters verified.');
