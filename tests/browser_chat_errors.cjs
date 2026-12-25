// Error-path checks for CI. Run the extra --worker-off check only with MLX stopped.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const origin = 'http://127.0.0.1:3000';
const stream = '**/api/v1/chat/stream';
async function run() {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(8000);
    const errors = [];
    const receipts = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(origin, { waitUntil: 'networkidle' });
    const cases = [
      ['invalid', /422/],
      ['network', /Connexion interrompue/],
      ['eof', /Flux incomplet/],
      ['error', /traitement a échoué/],
    ];
    if (process.argv.includes('--worker-off')) cases.push(['offline', /indisponible \(500\)/]);
    for (const [name, expected] of cases) {
      let posts = 0;
      await page.route(stream, async (route) => {
        const request = route.request();
        if (request.method() !== 'POST') return route.continue();
        posts++;
        if (name === 'offline') return route.continue();
        if (name === 'network') return route.abort('connectionreset');
        if (name === 'invalid')
          return route.continue({ postData: JSON.stringify({ ...request.postDataJSON(), top_k: 21 }) });
        // Empty or failed stream. No model output is supplied.
        return route.fulfill({
          headers: { 'Access-Control-Allow-Origin': origin },
          contentType: 'text/event-stream',
          body: name === 'error' ? 'event: error\ndata: {"code":500}\n\n' : ': ping\n\n',
        });
      });
      await page.getByLabel('Votre question').fill('Que signifie 30003 ?');
      await page.getByRole('button', { name: 'Envoyer' }).click();
      await page.getByRole('alert').filter({ hasText: expected }).waitFor();
      // Exceed the library's default retry delay, including a visibility change.
      await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
      await page.waitForTimeout(1300);
      assert.equal(posts, 1);
      assert.equal(await page.locator('.prose-answer').count(), 0);
      assert.equal(await page.locator('.metrics').count(), 0);
      receipts.push({ name, posts, alert: await page.locator('.feedback').innerText() });
      await page.unroute(stream);
    }
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ checked: new Date().toISOString(), receipts }, null, 2));
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
