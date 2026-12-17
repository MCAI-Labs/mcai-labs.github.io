// Regression tests for our own Pages artifact in the isolated CI runner.
import { chromium } from 'playwright-core';
import assert from 'node:assert/strict';
import { resolve, sep } from 'node:path';
import { readFileSync } from 'node:fs';

const root = 'https://mcai-labs.github.io/';
const dir = resolve('public');
const browser = await chromium.launch({ channel: 'chrome', headless: true });
try {
  for (const width of [390, 1440]) {
    const page = await browser.newPage({ viewport: { width, height: 900 } });
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    page.on('requestfailed', req => errors.push([req.url(), req.failure()?.errorText]));
    await page.route('**/*', async route => {
      const url = new URL(route.request().url());
      const path = resolve(dir, '.' + url.pathname + (url.pathname.endsWith('/') ? 'index.html' : ''));
      if (url.origin !== new URL(root).origin || !path.startsWith(dir + sep)) return route.abort();
      await route.fulfill({ path });
    });
    page.setDefaultTimeout(6000);
    const fits = async () => {
      await page.waitForLoadState('load');
      await page.locator('img').evaluateAll(images => Promise.all(images.map(img => img.decode())));
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
    };
    await page.goto(root);
    await fits();
    assert.equal(await page.locator('.card').count(), 4);
    assert(await page.locator('.brand img').evaluate(img => img.naturalWidth > 0));
    const art = await page.locator('.hero').evaluate(el => getComputedStyle(el,'::before').backgroundImage);
    assert(art.includes('.webp'));
    await page.getByRole('button', {name:'搜索教程'}).click();
    await page.getByRole('searchbox').fill('OS-001');
    await page.locator('#hits a:visible').filter({hasText:'OS-001'}).first().click();
    await page.waitForURL(root + 'open-source-lab/os-001/');
    for (const link of ['open-source-lab/os-001/', 'ai-coding/ai-001/', 'rust-course/rs-001/', 'embedded-rust/er-001/']) {
      if (page.url() !== root + link) await page.goto(root + link);
      await fits();
      await page.locator('a[href="#cite"]').click();
      await page.locator('#cite').waitFor({ state: 'visible' });
      assert(page.url().endsWith('#cite'));
      assert(await page.locator('article table').first().isVisible());
      assert(await page.locator('.codebox button').first().isVisible());
      await page.locator('article summary').first().click();
      assert(await page.locator('article details[open] p').first().isVisible());
      if (width > 960) {
        await page.locator('aside a').first().click();
        assert(page.url().includes('#'));
      }
    }
    for (const [, url] of readFileSync('public/sitemap.xml','utf8').matchAll(/<loc>([^<]+)<\/loc>/g)) {
      await page.goto(url);
      const graph = await page.locator('script[type="application/ld+json"]').textContent();
      assert(JSON.parse(graph)['@graph'].some(node => node.url === url));
      await fits();
    }
    assert.deepEqual(errors, []);
    console.log(width, 'px passed: page widths, artwork, search, navigation and lessons');
    await page.close();
  }
} finally { await browser.close(); }
