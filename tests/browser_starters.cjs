// Run manually against the local Compose stack and the native inference worker.
const { chromium } = require('playwright');
const fs = require('node:fs');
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
      page.on('request', (req) => { if (isStream(req)) row.posts++; });
      try {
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
        row.result = result;
        assert.equal(await turn.getAttribute('data-turn'), request_id);
        assert.equal(row.posts, 1);
        assert.equal(result.status, 'answered', result.abstention_reason || 'No answer');
        assert.deepEqual([...new Set(result.citations.map((c) => c.code))].sort(), codes);
        for (const citation of result.citations) {
          const button = turn.getByRole('button', { name: citation.citation_id, exact: true });
          assert(await button.count() > 0);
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
  assert(results.every((r) => r.passed), 'Inspect the saved results before accepting the starters');
}
check().catch((err) => { console.error(err); process.exitCode = 1; });
