// Run manually against the local Compose stack and the native inference worker.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const output = process.argv[2];
if (!output || fs.existsSync(output)) throw new Error('Choose a new output JSON path');
const expected = [['30003', '30007'], ['30003'], ['30007'], ['30005', '30006']];

async function check() {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN });
  const results = [];
  try {
    for (const [index, codes] of expected.entries()) {
      const page = await browser.newPage();
      const row = { index, codes, posts: 0, passed: false };
      results.push(row);
      const isStream = (req) => req.method() === 'POST' && req.url().endsWith('/api/v1/chat/stream');
      page.on('request', (req) => {
        if (isStream(req)) row.posts++;
      });
      if (process.env.CHAT_TEST_TRACES === '1') {
        const dir = path.resolve(__dirname, '../data/cache/starter-traces');
        fs.mkdirSync(dir, { recursive: true });
        await page.route('**/api/v1/chat/stream', async (route) => {
          const id = route.request().postDataJSON().session_id;
          assert.match(id, /^[a-f0-9-]{36}$/);
          fs.writeFileSync(path.join(dir, id + '.armed'), '', { flag: 'wx' });
          await route.continue();
        });
      }
      try {
        row.started = new Date().toISOString();
        await page.goto('http://127.0.0.1:3000/', { waitUntil: 'networkidle' });
        const buttons = page.locator('.starters button');
        assert.equal(await buttons.count(), expected.length);
        await buttons.nth(index).click();
        row.question = await page.getByLabel('Votre question').inputValue();
        const [res] = await Promise.all([
          page.waitForResponse((r) => isStream(r.request()), { timeout: 200000 }),
          page.getByRole('button', { name: 'Envoyer', exact: true }).click(),
        ]);
        assert.equal(res.status(), 200);
        const turn = page.locator('[data-turn]');
        await turn.waitFor({ timeout: 200000 });
        const body = res.request().postDataJSON();
        assert.equal(body.prompt, row.question);
        assert.equal(body.top_k, 5);
        assert.deepEqual(body.filters, { category: null, code: null });
        const url = new URL('/api/v1/sessions/' + body.session_id + '/history', res.url());
        const history = await (await page.request.get(url.href)).json();
        assert.equal(history.length, 1);
        const [{ result, request_id }] = history;
        row.request_id = request_id;
        row.session_id = body.session_id;
        row.result = result;
        row.browser_ms = await page.evaluate(
          (id) => JSON.parse(localStorage.getItem('telecom.timing.' + id)),
          request_id,
        );
        assert(row.browser_ms.first > 0 && row.browser_ms.total >= row.browser_ms.first);
        const frames = (await res.text())
          .split(/\r?\n\r?\n/)
          .filter((s) => s.startsWith('event:'))
          .map((s) => {
            const [event, data] = s.split(/\r?\n/);
            return { event: event.slice(7), data: JSON.parse(data.slice(6)) };
          });
        assert.equal(frames.at(-1).event, 'done');
        assert.equal(frames.at(-1).data.request_id, request_id);
        row.server_ms = frames.at(-1).data.timing_ms;
        assert.deepEqual(frames.find((f) => f.event === 'sources').data.sources, result.citations);
        assert.equal(
          frames.find(f=>f.event==='correction')?.data.text ?? frames
            .filter((f) => f.event === 'token')
            .map((f) => f.data.text)
            .join(''),
          result.answer,
        );
        assert.equal(await turn.getAttribute('data-turn'), request_id);
        assert.equal(row.posts, 1);
        assert.equal(result.status, 'answered', result.abstention_reason || 'No answer');
        assert.deepEqual([...new Set(result.citations.map((c) => c.code))].sort(), codes);
        for (const citation of result.citations) {
          const button = turn.getByRole('button', { name: citation.citation_id, exact: true });
          assert((await button.count()) > 0);
          await button.first().click();
          const selected = page.locator('.source-list .selected');
          assert.equal(await selected.locator('blockquote').textContent(), citation.content);
          assert.equal(citation.source, 'https://www.twilio.com/docs/api/errors/' + citation.code);
          assert.equal(await selected.locator('a').getAttribute('href'), citation.source);
        }
        row.passed = true;
      } catch (error) {
        row.error = error.message;
      } finally {
        await page.close();
        fs.writeFileSync(output, JSON.stringify(results, null, 2) + '\n');
        console.log(index + 1, row.passed ? 'OK' : row.error);
      }
    }
  } finally {
    await browser.close();
  }
  assert(
    results.every((r) => r.passed),
    'Inspect the saved results before accepting the starters',
  );
}
check().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
