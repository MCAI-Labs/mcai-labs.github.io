const search = document.querySelector('dialog');
const trigger = document.querySelector('#find');
const input = search.querySelector('input');
const statusLine = document.querySelector('#status');
const hits = document.querySelector('#hits');
let documents;
function render() {
  if (!documents) return;
  const query = input.value.trim().toLowerCase();
  const words = query.split(/\s+/);
  const rows = [];
  for (const doc of documents) {
    const title = doc.title.toLowerCase();
    const body = doc.text.toLowerCase();
    if (!query && !doc.lesson) continue;
    if (!words.every(w => title.includes(w) || body.includes(w))) continue;
    const score = words.reduce((n,w) => n + (title.startsWith(w) ? 8 : title.includes(w) ? 4 : 0), doc.lesson ? 1 : 0);
    const positions = words.map(w => body.indexOf(w)).filter(n => n >= 0);
    const start = Math.max(0, Math.min(body.length, ...positions) - 28);
    const link = document.createElement('a');
    link.href = doc.path;
    link.textContent = doc.title;
    if (query && positions.length) {
      const snippet = document.createElement('span');
      snippet.textContent = (start ? '…' : '') + doc.text.slice(start,start+105) + (body.length > start+105 ? '…' : '');
      link.append(snippet);
    }
    rows.push({link,score});
  }
  rows.sort((a,b) => b.score-a.score);
  hits.replaceChildren(...rows.map(row => row.link));
  statusLine.textContent = !query ? '全部教程' : rows.length ? '找到 ' + rows.length + ' 个页面' : '没有匹配的内容，试试「屏」或「MQTT」。';
  search.scrollTop = 0;
}
async function openSearch() {
  search.showModal();
  input.select();
  if (!documents) {
    statusLine.textContent = '正在加载全文索引…';
    try {
      const response = await fetch('/search.json');
      if (!response.ok) throw new Error();
      documents = await response.json();
    } catch {
      statusLine.textContent = '索引加载失败，请关闭后重新打开搜索。';
      return;
    }
  }
  render();
}
trigger.hidden = false;
trigger.onclick = openSearch;
document.addEventListener('keydown', e => {
  if (!e.target.matches('input, textarea, select, [contenteditable]') && e.key === '/' && !search.open && !e.metaKey && !e.ctrlKey && !e.isComposing) {
    e.preventDefault();
    openSearch();
  }
});
input.oninput = render;
input.onkeydown = e => {
  if (e.key === 'Enter' && !e.isComposing) {
    e.preventDefault();
    hits.querySelector('a')?.click();
  }
};
search.onclick = e => { if (e.target === search || e.target.closest('#hits a')) search.close(); };

for (const pre of document.querySelectorAll('article pre')) {
  const copy = document.createElement('button');
  const label = pre.querySelector('code[data-lang="text"]') && pre.closest('.maker-copy') ? '复制提示词' : '复制代码';
  copy.textContent = label;
  copy.setAttribute('aria-live','polite');
  let timer;
  copy.onclick = async () => {
    clearTimeout(timer);
    const code = pre.querySelector('code') || pre;
    try {
      await navigator.clipboard.writeText(code.textContent);
      copy.textContent = '已复制 ✓';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      copy.textContent = '已选中，请手动复制';
    }
    timer = setTimeout(() => { copy.textContent = label; }, 2400);
  };
  const box = document.createElement('div');
  box.className = 'codebox';
  pre.replaceWith(box);
  box.append(copy,pre);
}
const progress = document.querySelector('#reading-progress');
if (progress) {
  const article = document.querySelector('.paper article');
  const update = () => {
    const {top,height} = article.getBoundingClientRect();
    progress.value = Math.max(0, Math.min(100, -top * 100 / Math.max(1, height - innerHeight)));
  };
  progress.hidden = false;
  addEventListener('scroll',update,{passive:true});
  addEventListener('resize',update);
  new ResizeObserver(update).observe(article);
  update();
  const toc = document.querySelector('.toc');
  toc.onclick = e => { if (e.target.closest('a')) toc.open = false; };
}
