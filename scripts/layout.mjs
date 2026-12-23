import { testLearning } from "./learning.mjs";
// Regression tests for our own Pages artifact in the isolated CI runner.
import { chromium } from 'playwright-core';
import assert from 'node:assert/strict';
import { resolve, sep } from 'node:path';
import { readFileSync } from 'node:fs';

import { execFileSync } from 'node:child_process';

const root = execFileSync('python3', ['scripts/site_url.py'], {encoding:'utf8'}).trim();
const live = process.argv.includes('--live');
const dir = resolve('public');
const analyticsToken = process.env.CLOUDFLARE_WEB_ANALYTICS_TOKEN?.trim();
const beaconUrl = 'https://static.cloudflareinsights.com/beacon.min.js';
const browser = await chromium.launch({ channel: 'chrome', headless: true });
try {
  for (const width of [360, 390, 1440]) {
    const page = await browser.newPage({ viewport: { width, height: 900 } });
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    page.on('requestfailed', req => errors.push([req.url(), req.failure()?.errorText]));
    if (!live) await page.route('**/*', async route => {
      const url = new URL(route.request().url());
      const path = resolve(dir, '.' + url.pathname + (url.pathname.endsWith('/') ? 'index.html' : ''));
      if (url.origin !== new URL(root).origin || !path.startsWith(dir + sep)) return route.abort();
      await route.fulfill({ path });
    });
    // Keep automated visits out of the real audience totals.
    await page.route(beaconUrl, route => route.fulfill({
      contentType: 'application/javascript',
      headers: { 'access-control-allow-origin': '*' },
      body: '',
    }));
    page.setDefaultTimeout(live ? 15000 : 6000);
    await page.context().grantPermissions(['clipboard-read','clipboard-write'], {origin: root});
    const fits = async () => {
      await page.waitForLoadState('networkidle');
      await page.locator('img').evaluateAll(images => Promise.all(images.map(img => { img.loading = 'eager'; return img.decode(); })));
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
      const beacon = page.locator(`script[src="${beaconUrl}"]`);
      assert.equal(await beacon.count(), analyticsToken ? 1 : 0, page.url());
      if (analyticsToken) {
        assert.equal(await beacon.getAttribute('type'), 'module');
        const settings = JSON.parse(await beacon.getAttribute('data-cf-beacon'));
        assert(settings.token === analyticsToken, 'Unexpected Web Analytics site on ' + page.url());
        const policy = await page.locator('meta[http-equiv="Content-Security-Policy"]').getAttribute('content');
        assert.match(policy, /script-src [^;]*https:\/\/static\.cloudflareinsights\.com\/beacon\.min\.js/);
        assert.match(policy, /connect-src [^;]*https:\/\/cloudflareinsights\.com/);
      }
    };
    const checkFollow = async () => {
      const panel = page.getByRole('region', {name: '关注沐宸AI', exact: true});
      assert.equal(await panel.count(), 1);
      assert.equal(await panel.locator('img').count(), 3);
      for (const [channel, file] of [
        ['wechat', 'wechat-follow-qr.png'],
        ['douyin', 'douyin-follow-qr.png'],
        ['whatsapp', 'whatsapp-community-qr.png'],
      ]) {
        const qr = panel.locator('section#' + channel + ' img');
        assert.equal(await qr.getAttribute('src'), '/images/' + file);
        assert(await qr.evaluate(img => img.naturalWidth > 0 && img.getBoundingClientRect().width >= 140));
      }
      const douyin = 'https://www.douyin.com/user/MS4wLjABAAAAScAuXnPZKDE1BiEzBbExxdL9eQTYko4tfN2VIcTGJOI';
      assert.equal(await panel.getByRole('link', {name: '打开抖音主页 ↗'}).getAttribute('href'), douyin);
      assert.equal(await page.getByRole('contentinfo').getByRole('link', {name: '抖音 ↗'}).getAttribute('href'), douyin);
      assert.equal(await panel.getByRole('link', {name: '查看抖音二维码大图'}).getAttribute('href'),
        '/images/douyin-follow-qr.png');
      assert.match(await panel.getByRole('link', {name: '在 WhatsApp 中加入 ↗'}).getAttribute('href'),
        /^https:\/\/chat\.whatsapp\.com\/[A-Za-z0-9]+$/);
      assert.equal(await panel.getByRole('link', {name: '查看公众号推广图 →'}).getAttribute('href'),
        '/images/wechat-follow-card.png');
    };
    await page.goto(root);
    await fits();
    await checkFollow();
    await page.locator('.hero a[href="#follow"]').click();
    assert(page.url().endsWith('#follow'));
    assert.equal(await page.locator('.card').count(), 4);
    assert(await page.locator('.brand img').evaluate(img => img.naturalWidth > 0));
    const favicon = new URL(await page.locator('link[rel="icon"]').getAttribute('href'), root).href;
    await page.evaluate(async url => {
      const response = await fetch(url);
      if (!response.ok || !(await response.blob()).size) throw new Error(`Missing favicon: ${url}`);
    }, favicon);
    const art = await page.locator('.hero').evaluate(el => getComputedStyle(el,'::before').backgroundImage);
    assert(art.includes('.webp'));
    const preload = await page.evaluate(() => [...document.querySelectorAll('link[rel=preload][as=image]')]
      .filter(link => matchMedia(link.media).matches && link.fetchPriority === 'high').map(link => link.href));
    assert.equal(preload.length,1);
    assert(art.includes(preload[0]));
    const invite = await page.locator('#whatsapp .follow-action').getAttribute('href');
    await page.locator('.hero a[href="#whatsapp"]').click();
    await page.waitForURL(root + '#whatsapp');
    await page.goto(root + 'about/#whatsapp');
    await fits();
    await checkFollow();
    assert.equal(await page.locator('#whatsapp .follow-action').getAttribute('href'), invite);
    await page.goto(root);
    await page.getByRole('button', {name:'搜索教程'}).click();
    const field = page.getByRole('searchbox');
    await field.fill('valid_topic_name 0x90');
    await page.locator('#hits a[href="/open-source-lab/os-001/"] span').waitFor();
    await field.fill('mcai-no-such-page-987654');
    assert.equal(await page.locator('#hits a').count(),0);
    await field.fill('OS-000');
    await page.locator('#hits a[href="/open-source-lab/os-000/"]').waitFor();
    await field.fill('OS-001');
    await page.locator('#hits a:visible').filter({hasText:'OS-001'}).first().click();
    await page.waitForURL(root + 'open-source-lab/os-001/');
    for (const link of ['open-source-lab/os-001/', 'ai-coding/ai-001/', 'rust-course/rs-001/', 'embedded-rust/er-001/']) {
      if (page.url() !== root + link) await page.goto(root + link);
      await fits();
      await checkFollow();
      if (link === 'ai-coding/ai-001/') {
        assert.equal(await page.locator('article img[alt]').count(), 4);
        assert(await page.locator('article a[href="/open-source-lab/os-000/"]').count());
      }
      const progress = page.locator('#reading-progress');
      assert.equal(await progress.evaluate(el => el.value),0);
      if (width <= 960) {
        await page.locator('.toc summary').click();
        await page.locator('.toc a').first().click();
        assert(page.url().includes('#'));
        assert(!await page.locator('.toc[open]').count());
      }
      await page.locator('a[href="#cite"]').click();
      await page.waitForFunction(() => document.querySelector('#reading-progress').value > 99);
      assert(await page.locator('.pager a').count() >= 1);
      await page.locator('#cite').waitFor({ state: 'visible' });
      assert(page.url().endsWith('#cite'));
      assert(await page.locator('article table').first().isVisible());
      assert(await page.locator('.codebox button').first().isVisible());
      const copy = page.locator('.codebox button').first();
      await copy.click();
      await page.getByText('已复制 ✓',{exact:true}).waitFor();
      const copied = await page.evaluate(() => navigator.clipboard.readText());
      assert(copied && copied === await page.locator('.codebox pre').first().textContent());
      await page.locator('article summary').first().click();
      assert(await page.locator('article details[open] p').first().isVisible());
      if (width > 960) {
        await page.locator('aside a').first().click();
        assert(page.url().includes('#'));
      }
    }
    const prev = page.locator('.pager [rel="prev"]');
    const previous = new URL(await prev.getAttribute('href'),root).href;
    await prev.click();
    await page.waitForURL(previous);
    await fits();
    await page.locator('.pager [rel="next"]').click();
    await page.waitForURL(root+'embedded-rust/er-001/');
    await fits();
    if (!live) {
      // Exercise unsupported clipboard APIs in this isolated test page.
      await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', {value: undefined}));
      await page.locator('.codebox button').first().click();
      await page.getByText('已选中，请手动复制',{exact:true}).waitFor();
      assert(await page.evaluate(() => getSelection().toString().length > 0));
    }
    assert.equal(await page.locator('.rss').getAttribute('href'),'/rss.xml');
    if (live) {
      const feed = await page.request.get(root+'rss.xml');
      assert(feed.ok() && (await feed.text()).includes('<rss '));
    }
    const sitemap = live ? await (await page.request.get(root+'sitemap.xml')).text() : readFileSync('public/sitemap.xml','utf8');
    assert(sitemap.includes('<loc>'+root+'</loc>'));
    const displayLesson = root + 'embedded-rust/er-002/';
    assert(sitemap.includes('<loc>' + displayLesson + '</loc>'));
    for (const [, url] of sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)) {
      await page.goto(url);
      const graph = await page.locator('script[type="application/ld+json"]').textContent();
      assert(JSON.parse(graph)['@graph'].some(node => node.url === url));
      await fits();
      if (url === displayLesson) {
        assert.equal(await page.locator('article img[alt]').count(), 3);
        for (const [name, expected] of [
          ['experiment.rs', 'use moteframe_display'],
          ['bus-trace.csv', 'cached_window,8,4,24,12'],
        ]) {
          const href = await page.locator(`article a[href$="/${name}"]`).getAttribute('href');
          const target = new URL(href, displayLesson);
          assert.equal(target.href, displayLesson + name);
          let contents;
          if (live) {
            const response = await page.request.get(target.href);
            assert(response.ok(), target.href);
            contents = await response.text();
          } else {
            contents = readFileSync(resolve(dir, '.' + target.pathname), 'utf8');
          }
          assert(contents.includes(expected), target.href);
        }
      }
    }
    await page.goto(root + 'story/');
    await fits();
    await checkFollow();
    await page.goto(root + 'open-source-lab/os-000/');
    await fits();
    await checkFollow();
    assert.equal(await page.locator('article img[alt]').count(), 4);
    assert(await page.locator('article a[href="/story/"]').count());
    assert((await page.locator('article').innerText()).includes('WearBase'));
    assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'), page.url());
    assert(await page.locator('article a[href="/ai-coding/ai-001/"]').count());
    const newsArticle = root + 'ai-news/2026-12-22/morning/';
    await page.goto(newsArticle);
    await fits();
    await checkFollow();
    const newsBody = await page.locator('article').innerHTML();
    for (const channel of ['wechat', 'douyin']) {
      const entry = newsArticle + channel + '/';
      const response = await page.goto(entry);
      assert.equal(response.status(), 200, entry);
      assert.equal(page.url(), entry);
      await fits();
      assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'), newsArticle);
      assert.equal(await page.locator('meta[name=robots]').getAttribute('content'), 'noindex, follow');
      assert.equal(await page.locator('article').innerHTML(), newsBody);
    }
    await testLearning(page,root,fits);
    // Chromium can cancel a redundant favicon load when navigating. Its payload was
    // verified above, and fits still decodes the displayed logo on every page.
    assert.deepEqual(errors.filter(error =>
      !(Array.isArray(error) && error[0] === favicon && error[1] === 'net::ERR_ABORTED')), []);
    console.log(width, 'px passed: layout, full-text search, pager, contents, clipboard, progress and lessons');
    await page.close();
  }
} finally { await browser.close(); }
