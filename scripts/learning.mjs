import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

export async function testLearning(page, root, fits) {
  const el = selector => page.locator(selector);
  const text = selector => el(selector).textContent();
  const go = async path => {
    await page.goto(root + path);
    await fits();
  };
  await go('');
  assert.equal(await el('.tile').count(), 8);
  assert(await el('.lesson').count() > 0);
  const introductoryLessons = await el('#quick-start a').evaluateAll(links => links.map(a => a.pathname));
  assert.deepEqual(introductoryLessons, [
    '/ai-coding/ai-001/', '/rust-course/rs-001/', '/embedded-rust/er-001/', '/open-source-lab/os-001/',
  ]);

  await go('labs/');
  await el('#os-001 output').waitFor();
  const questions = el('.lab-index a');
  assert.equal(await questions.count(), 4);
  for (const question of await questions.all()) {
    const target = await question.getAttribute('href');
    assert.match(await question.textContent(), /？/);
    await question.click();
    assert.equal(new URL(page.url()).hash, target);
    assert.match(await el(target).innerText(), /先试什么[\s\S]*怎么看结果/);
  }
  await el('.lab-replay-link a').click();
  assert.equal(new URL(page.url()).hash, '#er-002');
  assert.equal(await el('#er-002 a[href$="#dong-shou-fu-xian"]').count(), 1);
  for (const [name, expected] of [
    ['experiment.rs', 'use moteframe_display'],
    ['bus-trace.csv', 'cached_window,8,4,24,12'],
  ]) {
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      el(`#er-002 a[href$="/${name}"][download]`).click(),
    ]);
    assert.equal(download.suggestedFilename(), name);
    assert((await readFile(await download.path(), 'utf8')).includes(expected));
  }
  assert.match(await text('#ai-001 output'), /已识别 验收标准/);
  await el('textarea').fill('尽量\n尽量');
  assert.match(await text('#ai-001 output'), /模糊措辞.*\n.*重复行/);
  assert.match(await text('#rs-001 output'), /合计 300 KiB/);
  await el('#buffers').selectOption('1');
  assert.match(await text('#rs-001 output'), /单帧 153600 B · 150 KiB\n合计 150 KiB/);
  await el('#buffers').selectOption('2');
  await el('#fw').fill('0');
  assert.match(await text('#rs-001 output'), /整数/);
  await el('#fw').fill('65');
  await el('#fh').fill('8');
  assert.match(await text('#rs-001 output'), /1040 B/);
  assert.match(await text('#er-001 output'), /暂存 64 B.*整帧 16 次/);
  await el('#batch').fill('30');
  assert.match(await text('#er-001 output'), /整帧 24 次/);
  await el('#batch').fill('8');
  assert.match(await text('#er-001 output'), /暂存 16 B.*整帧 64 次/);
  await el('#play').click();
  await page.waitForFunction(() => document.querySelector('#step').textContent === '64 / 64 次');
  await el('#topic').fill('devices/+/status');
  assert.match(await text('#os-001 output'), /不能包含/);
  await el('#topic').fill('devices/001/status');
  assert.match(await text('#os-001 output'), /具体主题名有效/);
  await el('#topic').fill('屏'.repeat(171));
  assert.match(await text('#os-001 output'), /513 B/);
  await el('#topic').fill('screen');
  await el('#topic').press('/');
  assert.equal(await el('#topic').inputValue(),'screen/');
  assert.match(await text('#os-001 output'), /有效/);
  await el('#er-001 button[data-lab]').click();
  await fits();
  const tracks = [
    ['ai-coding', 'ai-001', '03-context-engineering', 'ai-编程实战'],
    ['rust-course', 'rs-001', '01-getting-started', 'rust-课堂'],
    ['embedded-rust', 'er-001', '09-graphics', 'rust-嵌入式'],
    ['open-source-lab', 'os-001', 'projects/motemq', '开源工坊'],
  ];
  const plan = 'https://github.com/MCAI-Labs/roadmap/blob/main/series/content-roadmap.md';
  const previewCodes = new Map();
  const catalog = await page.evaluate(async () => {
    const response = await fetch('/lessons.json');
    if (!response.ok) throw new Error('Could not load the lesson catalog');
    return response.json();
  });
  let firstBatchTotal = 0;
  for (const [repo, code, chapter, anchor] of tracks) {
    await go(repo + '/');
    const href = `/${repo}/${code}/`;
    const row = el('.chapter').filter({has: el(`h3 a[href$="/${chapter}/"]`)});
    assert(await el(`.course-start a[href="${href}"]`).isVisible());
    assert.equal(await row.locator(`.chapter-lessons a[href="${href}"]`).count(), 1);
    const planned = (await el('.chapter-lessons div:nth-child(2) li').allTextContents())
      .flatMap(item => item.match(/^[A-Z]{2}-\d{3}(?= · )/) ?? []).sort();
    previewCodes.set(repo, planned.slice(0, 3));
    const visible = await el('.course-start .entry b').allTextContents();
    assert(planned.every(code => !visible.includes(code)), `${repo} lists a published lesson as planned`);
    assert.equal(await el(`.chapter-guide > p > a[href="${plan}#${anchor}"]`).count(), 1);
    const prefix = code.slice(0, 2);
    const firstBatch = Array.from({ length: 10 }, (_, i) =>
      catalog[`${prefix}-${String(i + 1).padStart(3, '0')}`]).filter(Boolean);
    firstBatchTotal += firstBatch.length;
    assert((await el('.chapter-guide > p > strong').textContent()).includes(`${firstBatch.length}/10`));
    for (const lesson of firstBatch) {
      assert.equal(await el(`.chapter-lessons a[href="${lesson.url}"]`).count(), 1);
    }
    if (repo === 'embedded-rust') {
      assert(await el('.course-start a[href="/embedded-rust/er-002/"]').isVisible());
      assert.equal(await row.locator('a[href="/embedded-rust/er-002/"]').count(), 1);
    }
    if (repo === 'open-source-lab') {
      assert.equal(await el('.course-start a[href="/open-source-lab/os-000/"]').count(), 0);
      assert(await el('.entry[href="/open-source-lab/os-000/"]').isVisible());
    }
  }
  await go('roadmap/');
  assert(await el('.route-intro + h2 + p').textContent().then(value => value.includes(`${firstBatchTotal}/40`)));
  for (const [repo, code, , anchor] of tracks) {
    const group = el(`.route-track#${repo}`);
    assert(await group.locator(`a[href="/${repo}/${code}/"]`).isVisible());
    const link = group.locator(`a[href="${plan}#${anchor}"]`);
    assert(await link.isVisible());
    for (const planned of previewCodes.get(repo)) assert((await link.textContent()).includes(planned));
  }
  assert(await el(`.route-next a[href="${plan}#其余-360-篇的阶段目标"]`).isVisible());
  await el('[data-done="rs-001"]').click();
  await go('rust-course/rs-001/');
  assert.match(await text('#done'), /已完成/);
  await el('#save').click();
  await el('.prefs summary').click();
  await el('#theme').selectOption('dark');
  await el('#size').selectOption('xl');
  await el('#measure').selectOption('wide');
  await el('#wrap').check();
  await el('#numbers').check();
  await el('.prefs summary').click();
  await fits();
  await el('#share').click();
  await page.getByText('链接已复制',{exact:true}).waitFor();
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()),root+'rust-course/rs-001/');
  await page.evaluate(() => scrollTo(0,850));
  await go('me/');
  await el('#saved a').waitFor();
  assert.match(await text('#totals'), /完成课程 1 .*收藏 1.*完成实验 1/);
  assert.equal(await el('html').getAttribute('data-theme'),'dark');
  assert.equal(await el('html').getAttribute('data-size'),'xl');
  const download = page.waitForEvent('download');
  await el('#backup').click();
  const stream = await (await download).createReadStream();
  const chunks = [];
  for await (const chunk of stream) chunks.push(chunk);
  const buffer = Buffer.concat(chunks);
  assert.equal(JSON.parse(buffer).records['rs-001'].position,850);
  const upload = buffer => el('#restore').setInputFiles({name:'data.json',mimeType:'application/json',buffer});
  await upload(Buffer.from('{}'));
  await page.getByText('备份无效，原记录已保留').waitFor();
  assert.equal(await el('#saved a').count(),1);
  page.once('dialog',dialog => dialog.accept());
  await el('#reset').click();
  assert.equal(await el('#saved a').count(),0);
  page.once('dialog',dialog => dialog.accept());
  await upload(buffer);
  await el('#saved a').waitFor();
  await el('#recent a').first().click();
  await page.waitForFunction(() => Math.abs(scrollY - 850) < 5);
  await fits();
  await go('projects/');
  assert.equal(await el('.project').count(),4);
  assert.match(await text('#motemq-stats'), /Stars.*Forks/);
  await go('');
  await el('.hero a[href="/story/"]').click();
  await el('#story article').waitFor();
  await fits();
  assert.equal(await text('#story h1'), '一个爸爸，和一个小问号');
  assert.match(await text('#story article'), /因为爸爸也和你一样，对这个世界充满了好奇。/);
  assert(await el('.story-head img').evaluate(img => img.naturalWidth > 0));
  await go('about/#story');
  assert.equal(await el('article a[href="/story/"]').count(), 1);
  await go('about/#wechat');
  assert.match(await text('#wechat'), /沐宸AI/);
  console.log('Learning map, WASM labs, backup, settings, sharing and projects passed');
}
