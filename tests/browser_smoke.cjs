const {chromium} = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({headless:true, executablePath:process.env.CHROME_BIN});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.setDefaultTimeout(8000);
    await page.goto('http://127.0.0.1:3000/', {waitUntil:'networkidle'});
    const degraded = process.argv.includes('--degraded');
    for (const service of ['API','PostgreSQL','Qdrant']) {
      const status = await page.locator('[data-service="'+service+'"]').getAttribute('data-ready');
      assert.equal(status, String(!(service === 'Qdrant' && degraded)), service);
    }
    assert.equal(await page.locator('.docs').getAttribute('href'), 'http://127.0.0.1:8000/docs');
    await page.getByRole('button',{name:'Fiches Twilio'}).click();
    assert.equal(await page.locator('.choices button').count(), 34);
    await page.getByRole('combobox',{name:'Catégorie des fiches'}).selectOption('compte');
    assert.equal(await page.locator('.choices button').count(),3);
    await page.getByRole('combobox',{name:'Catégorie des fiches'}).selectOption('');
    const search = page.getByRole('searchbox');
    await search.fill('30007');
    await page.getByText('1 FICHE SUR 34').waitFor();
    assert.equal(await page.locator('article a').getAttribute('href'), 'https://www.twilio.com/docs/api/errors/30007');
    await search.fill('99999');
    await page.getByText('Aucune fiche trouvée').waitFor();
    await page.getByText('Effacer la recherche').click();
    await page.locator('.choices').getByRole('button',{name:/30003/}).click();
    await page.locator('article').getByText('Unreachable destination handset').waitFor();
    for(const width of [375,1280]){
      await page.setViewportSize({ width, height: 850 });
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
    }
    assert.deepEqual(errors, []);
    console.log('PASS: service states, sources, filtering, empty state, selection, mobile and desktop widths', {degraded});
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e); process.exitCode=1;});
