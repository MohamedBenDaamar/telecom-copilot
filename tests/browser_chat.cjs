// Run against Compose and the native M5 worker. Only public diagnostic prompts.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const output = process.argv[2];
if (!output || fs.existsSync(output)) throw new Error('Choose a new evidence directory');
fs.mkdirSync(output);
const log = process.env.CHAT_WORKER_LOG || 'data/cache/m5-worker.log';
const desktop = { width: 1440, height: 900 };
const mobile = { width: 390, height: 844 };
const report = { started: new Date().toISOString(), desktop, mobile, posts: [], phases: [], errors: [] };
const save = () =>
  fs.writeFileSync(path.join(output, 'receipt.json'), JSON.stringify(report, null, 2) + '\n');
const percent = (value) =>
  new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(
    value * 100,
  ) + ' %';
const fmt = (ms) =>
  new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(
    ms / 1000,
  ) + ' s';
const url = 'http://127.0.0.1:3000/';
const historyUrl = (id) => 'http://127.0.0.1:8000/api/v1/sessions/' + id + '/history';
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN });
  const page = await browser.newPage({ viewport: desktop });
  report.browser = browser.version();
  const button = (name) => page.getByRole('button', { name, exact: true });
  const question = page.getByLabel('Votre question');
  const shot = async (name) => {
    await page.evaluate(() => document.fonts.ready);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({ path: path.join(output, name + '.png') });
  };
  const read = async (id) => {
    const res = await page.request.get(historyUrl(id));
    assert.equal(res.status(), 200);
    return res.json();
  };
  const phase = async (value) => {
    const el = page.locator('[data-phase="' + value + '"]');
    await el.waitFor({ timeout: 60000 });
    const id = await el.getAttribute('data-request');
    assert.ok(id);
    report.phases.push({ value, id, at: new Date().toISOString() });
    return id;
  };
  page.on('pageerror', (e) => report.errors.push(e.message));
  page.on('request', (r) => {
    if (r.method() === 'POST' && r.url().endsWith('/chat/stream')) report.posts.push(r.postDataJSON());
  });
  try {
    await page.goto(url, { waitUntil: 'networkidle' });
    await shot('accueil');
    await page.setViewportSize(mobile);
    await shot('mobile');
    await button('Menu des conversations').click();
    await button('Nouvelle conversation').click();
    await page.setViewportSize(desktop);
    await page.getByText('Comparer deux codes').click();
    assert.match(await question.inputValue(), /30003 et 30007/);
    const response = page.waitForResponse(
      (r) => r.url().endsWith('/chat/stream') && r.request().method() === 'POST',
    );
    await button('Envoyer').click();
    // The semantic shortcut can finish planning between two browser frames.
    const id = await phase('planning');
    await page.locator('.draft').waitFor({timeout: 180000});
    assert.equal(await page.locator('.prose-answer').count(), 0);
    await shot('generation');
    const turn = page.locator('[data-turn="' + id + '"]');
    await turn.waitFor({ timeout: 190000 });
    const stream = await response;
    assert.equal(stream.status(), 200);
    const frames = (await stream.text())
      .split(/\r?\n\r?\n/)
      .filter((s) => s.startsWith('event:'))
      .map((s) => {
        const [event, data] = s.split(/\r?\n/);
        return { event: event.slice(7), data: JSON.parse(data.slice(6)) };
      });
    assert.match(frames.map((f) => f.event).join(' '), /^status( status)*( token)+ sources( correction)? done$/);
    assert.deepEqual(frames.filter((f) => f.event === 'status').map((f) => f.data.phase),
      ['preparing', 'loading', 'planning', 'retrieving', 'reranking', 'generating']);
    const done = frames.at(-1).data;
    const session = report.posts[0].session_id;
    const [row] = await read(session);
    const times = await page.evaluate(
      (id) => JSON.parse(localStorage.getItem('telecom.timing.' + id)),
      id,
    );
    report.comparison = {
      done,
      times,
      result: row.result,
      metrics: await turn.locator('.metrics').innerText(),
    };
    save();
    assert.equal(id, done.request_id);
    assert.equal(row.request_id, id);
    assert.equal(
      row.result.answer,
      frames.find(f=>f.event==='correction')?.data.text ?? frames
        .filter((f) => f.event === 'token')
        .map((f) => f.data.text)
        .join(''),
    );
    assert.equal(done.answer,row.result.answer);
    assert.ok(done.ranking.length>0 && done.ranking.length<=20);
    assert.deepEqual(done.ranking,row.result.ranking);
    assert.ok(frames.filter(f=>f.event==='token').every(f=>f.data.provisional===true));
    const citations = row.result.citations;
    assert.deepEqual(citations, frames.find((f) => f.event === 'sources').data.sources);
    assert.deepEqual([...new Set(citations.map((c) => c.code))].sort(), ['30003', '30007']);
    const average = citations.reduce((n, c) => n + c.score, 0) / citations.length;
    report.comparison.average = average;
    assert(times.first > 0 && times.first <= times.total);
    for (const metric of [fmt(times.first), fmt(times.total), percent(average)])
      assert(report.comparison.metrics.includes(metric));
    const visible = await turn.locator('.prose-answer').innerText();
    const normalize = (text) =>
      text
        .replace(/\[(C\d+)\]/g, '$1')
        .replace(/\s+/g, ' ')
        .trim();
    assert.equal(normalize(visible), normalize(row.result.answer));
    const answer = await turn.innerText();
    await shot('conversation');
    for (const c of citations) {
      await turn.getByRole('button', { name: c.citation_id, exact: true }).first().click();
      const selected = page.locator('.source-list .selected');
      assert.equal(await selected.locator('blockquote').textContent(), c.content);
      assert.equal(await selected.locator('a').getAttribute('href'), c.source);
      for (const label of [c.code, c.section, c.title, percent(c.score)])
        assert((await selected.innerText()).includes(label));
    }
    await shot('sources');
    await button('Fermer les sources').click();
    const restore = page.waitForResponse(historyUrl(session));
    await page.reload();
    assert.deepEqual(await (await restore).json(), [row]);
    await turn.waitFor();
    assert.equal(await turn.innerText(), answer);
    report.restored = true;
    await page.setViewportSize(mobile);
    await turn.locator('button.citation').first().click();
    await shot('mobile-source');
    await button('Fermer les sources').click();
    await page.getByRole('button', { name: /Filtres/ }).click();
    await page.getByLabel('Passages (top_k)').selectOption('4');
    await page.getByLabel('Catégorie').selectOption('destination');
    await page.getByLabel('Code Twilio').fill('999');
    await question.fill('Quels contrôles effectuer sur le téléphone pour le code 30003 ?');
    assert(await button('Envoyer').isDisabled());
    await page.getByLabel('Code Twilio').fill('30003');
    await shot('mobile-filtres');
    await button('Envoyer').click();
    const cancelled = await phase('generating');
    await wait(900);
    const start = Date.now();
    await button('Arrêter').click();
    await page.getByText('Génération arrêtée.').waitFor();
    let lines = [];
    for (let i = 0; i < 100; i++) {
      lines = fs
        .readFileSync(log, 'utf8')
        .split('\n')
        .filter((s) => s.startsWith(cancelled + ' '));
      if (lines.at(-1)?.endsWith('exit=-9')) break;
      await wait(100);
    }
    report.cancelled = { id: cancelled, worker: lines, observedMsAfterClickStart: Date.now() - start };
    assert(lines.includes(cancelled + ' disconnect'));
    assert.equal(lines.at(-1), lines[0].replace('started', 'stopped') + ' exit=-9');
    assert.deepEqual(await read(session), [row]);
    assert.deepEqual(report.posts[1].filters, { category: 'destination', code: '30003' });
    assert.equal(report.posts[1].top_k, 4);
    assert.equal(report.posts[1].session_id, session);
    await button('Menu des conversations').click();
    await button('Nouvelle conversation').click();
    await question.fill('Quelle météo demain à Tunis ?');
    await question.press('Enter');
    await page.locator('[data-turn]').waitFor({timeout:190000});
    assert.equal(await page.locator('.citation').count(), 0);
    assert.notEqual(report.posts[2].session_id, session);
    const [outside] = await read(report.posts[2].session_id);
    assert.ok(outside.result.status==='abstained' || (outside.result.status==='guidance' && outside.result.route.tool==='outside'));
    report.outside = outside.result;
    await page.setViewportSize(desktop);
    await page.locator('.recents button').last().click();
    await turn.waitFor();
    assert.equal(await turn.innerText(), answer);
    assert.equal(report.posts.length, 3);
    assert.deepEqual(report.errors, []);
    report.finished = new Date().toISOString();
    console.log('PASS', report.comparison.metrics, report.cancelled);
  } finally {
    save();
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
