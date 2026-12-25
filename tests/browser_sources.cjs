// Two turns in one browser session. Replay public M6 examples without invoking an inference service.
const { chromium } = require('playwright');
const { randomUUID } = require('node:crypto');
const assert = require('node:assert/strict');
const { comparison, outside, posts } = require('../docs/benchmarks/m6-final/receipt.json');

async function run() {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN });
  let release;
  const delayed = new Promise((resolve) => {
    release = resolve;
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.setDefaultTimeout(8000);
    const sessions = [];
    await page.route('**/api/v1/chat/stream', async (route) => {
      const { session_id } = route.request().postDataJSON();
      sessions.push(session_id);
      const result = sessions.length === 1 ? comparison.result : outside;
      if (sessions.length === 2) await delayed;
      const ids = { session_id, request_id: randomUUID() };
      const frame = (name, data) => 'event: ' + name + '\ndata: ' + JSON.stringify(data) + '\n\n';
      await route.fulfill({
        contentType: 'text/event-stream',
        headers: { 'Access-Control-Allow-Origin': 'http://127.0.0.1:3000' },
        body:
          frame('status', { ...ids, phase: 'retrieving' }) +
          frame('sources', { sources: result.citations }) +
          frame('token', { text: result.answer }) +
          frame('done', { ...ids, status: result.status }),
      });
    });
    await page.goto('http://127.0.0.1:3000/', { waitUntil: 'networkidle' });
    const ask = async (prompt) => {
      await page.getByLabel('Votre question').fill(prompt);
      await page.getByRole('button', { name: 'Envoyer' }).click();
    };
    const header = page.locator('.sources-btn');
    const cited = page.locator('[data-turn]').first().locator('button.citation').first();
    const sources = page.locator('.source-list section');
    await ask(posts[0].prompt);
    await cited.click();
    assert.equal(await sources.count(), comparison.result.citations.length);
    await ask(posts[2].prompt);
    await page.getByRole('button', { name: 'Arrêter' }).waitFor();
    await header.click();
    const pendingCount = await header.locator('.count').innerText();
    const pendingSources = await sources.count();
    release();
    await page.getByText('Preuves insuffisantes').waitFor();
    assert.equal(await header.locator('.count').innerText(), '0');
    assert.equal(await sources.count(), 0);
    assert.equal(pendingCount, '0');
    assert.equal(pendingSources, 0);
    assert.equal(await page.locator('.evidence blockquote').count(), 0);
    assert.equal(sessions.length, 2);
    assert.equal(sessions[0], sessions[1]);
    await cited.click();
    assert.equal(await sources.count(), comparison.result.citations.length);
    await header.click();
    await header.click();
    assert.equal(await sources.count(), 0);
    console.log('PASS: fresh sources during and after abstention, earlier citations still available');
  } finally {
    release();
    await browser.close();
  }
}
run().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
