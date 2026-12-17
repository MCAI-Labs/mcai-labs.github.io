const search = document.querySelector('dialog');
const trigger = document.querySelector('#find');
const input = search.querySelector('input');
const results = [...search.querySelectorAll('#hits a')];
trigger.hidden = false;
function openSearch() {
  search.showModal();
  input.focus();
  input.select();
}
trigger.onclick = openSearch;
document.addEventListener('keydown', e => {
  if (e.key === '/' && !search.open && !e.metaKey && !e.ctrlKey) {
    e.preventDefault();
    openSearch();
  }
});
input.oninput = () => {
  const words = input.value.toLowerCase().trim().split(/\s+/);
  for (const a of results) {
    const text = (a.textContent + ' ' + a.dataset.text).toLowerCase();
    a.hidden = !words.every(word => text.includes(word));
  }
  search.querySelector('p').hidden = results.some(a => !a.hidden);
};
input.onkeydown = e => {
  if (e.key === 'Enter') {
    e.preventDefault();
    results.find(a => !a.hidden)?.click();
  }
};
search.onclick = e => { if (e.target === search) search.close(); };
for (const pre of document.querySelectorAll('article pre')) {
  if (!navigator.clipboard) break;
  const copy = document.createElement('button');
  copy.textContent = '复制';
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(pre.innerText);
      copy.textContent = '已复制';
    } catch { copy.textContent = '请手动复制'; }
    setTimeout(() => { copy.textContent = '复制'; }, 1800);
  };
  const box = document.createElement('div');
  box.className = 'codebox';
  pre.replaceWith(box);
  box.append(copy,pre);
}
