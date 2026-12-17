(() => {
  const $ = q => document.querySelector(q);
  const all = q => document.querySelectorAll(q);
  const key = 'mcai-learning-v1';
  const settings = 'mcai-reading-v1';
  function read(k) {
    try { return JSON.parse(localStorage.getItem(k)) || {}; }
    catch { $('#storage-warning').hidden = false; return {}; }
  }
  function persist(k, data) {
    try { localStorage.setItem(k, JSON.stringify(data)); return true; }
    catch { $('#storage-warning').hidden = false; return false; }
  }
  const prefs = read(settings);
  const media = matchMedia('(prefers-color-scheme: dark)');
  const html = document.documentElement;
  function apply() {
    html.dataset.theme = $('#theme').value === 'auto' ? (media.matches ? 'dark' : 'light') : $('#theme').value;
    html.dataset.size = $('#size').value;
    html.dataset.measure = $('#measure').value;
    html.classList.toggle('wrap-code', $('#wrap').checked);
    html.classList.toggle('line-numbers', $('#numbers').checked);
  }
  for (const control of all('.prefs select, .prefs input')) {
    const prop = control.type === 'checkbox' ? 'checked' : 'value';
    if (Object.hasOwn(prefs, control.id)) control[prop] = prefs[control.id];
    control.onchange = () => {
      prefs[control.id] = control[prop];
      apply();
      persist(settings, prefs);
    };
  }
  media.addEventListener('change', apply);
  apply();
  document.addEventListener('click', e => {
    if (!e.target.closest('.prefs')) $('.prefs').open = false;
  });
  for (const pre of all('.codebox pre')) {
    const code = pre.querySelector('code') || pre;
    const lines = code.textContent.split('\n');
    code.replaceChildren(...lines.map((line,i) => {
      const span = document.createElement('span');
      span.className = 'code-line';
      span.textContent = line + (i < lines.length - 1 ? '\n' : '');
      return span;
    }));
  }

  let data = read(key);
  const item = id => data[id] ||= {};
  function toggle(button, id, prop, labels) {
    function update() {
      const on = !!data[id]?.[prop];
      button.textContent = labels[+on];
      button.setAttribute('aria-pressed', String(on));
    }
    button.onclick = () => {
      const record = item(id);
      record[prop] = !record[prop];
      persist(key, data);
      update();
    };
    update();
  }
  function connect() {
    for (const btn of all('[data-done]')) toggle(btn,btn.dataset.done,'done',['标记完成','已完成 ✓']);
    for (const btn of all('[data-lab]')) toggle(btn,btn.dataset.lab,'lab',['完成实验','实验已完成 ✓']);
  }
  connect();
  addEventListener('labs-ready',connect);
  const tools = $('#lesson-tools');
  if (tools) {
    const id = tools.dataset.code;
    const record = item(id);
    record.at = Date.now();
    persist(key, data);
    toggle($('#save'),id,'saved',['收藏','已收藏 ★']);
    toggle($('#done'),id,'done',['标记完成','已完成 ✓']);
    const previous = record.position;
    if (previous > 0) {
      $('#resume').hidden = false;
      $('#resume').onclick = () => window.scrollTo(0,previous);
      if (location.hash === "#resume") addEventListener("load", () => requestAnimationFrame(() => window.scrollTo(0,previous)));
    }
    const remember = () => {
      const fresh = read(key);
      if (fresh[id]?.at !== record.at) return;
      fresh[id].position = Math.max(0,Math.round(scrollY));
      persist(key, fresh);
    };
    addEventListener('pagehide', remember);
    document.addEventListener('visibilitychange', () => { if (document.hidden) remember(); });
    $('#share').onclick = async e => {
      const url = $('link[rel=canonical]').href;
      try {
        await navigator.clipboard.writeText(url);
        e.target.textContent = '链接已复制';
      } catch { prompt('请复制课程链接',url); }
    };
  }
  if (!$('#totals')) return;
  function validate(file, catalog) {
    if (file?.version !== 1 || !file.records || typeof file.records !== 'object' || Array.isArray(file.records)) throw Error();
    for (const [id,record] of Object.entries(file.records)) {
      if (!Object.hasOwn(catalog,id) || !record || typeof record !== 'object' || Array.isArray(record)) throw Error();
      for (const [k,value] of Object.entries(record)) {
        if (['at','position'].includes(k) ? !Number.isSafeInteger(value) || value < 0 :
          !['done','saved','lab'].includes(k) || typeof value !== 'boolean') throw Error();
      }
    }
    return file.records;
  }
  async function dashboard() {
    const catalog = await (await fetch('/lessons.json')).json();
    const ids = Object.keys(catalog);
    function render() {
      const count = prop => ids.filter(id => data[id]?.[prop]).length;
      $('#totals').textContent = '完成课程 ' + count('done') + ' / ' + ids.length + '　收藏 ' + count('saved') + '　完成实验 ' + count('lab') + ' / 4';
      $('#bars').replaceChildren();
      for (const track of new Set(ids.map(id => catalog[id].track))) {
        const group = ids.filter(id => catalog[id].track === track);
        const label = document.createElement('label');
        const bar = document.createElement('progress');
        bar.max = group.length;
        bar.value = group.filter(id => data[id]?.done).length;
        label.append(track,bar,bar.value + ' / ' + bar.max);
        $('#bars').append(label);
      }
      for (const prop of ['recent','saved']) {
        const box = $('#'+prop);
        box.replaceChildren();
        for (const id of ids.filter(id => data[id]?.[prop === 'recent' ? 'at' : 'saved'])
            .sort((a,b) => (data[b].at || 0) - (data[a].at || 0))) {
          const link = document.createElement('a');
          link.href = catalog[id].url + (prop === 'recent' && data[id].position ? '#resume' : '');
          link.className = 'tile';
          link.textContent = id.toUpperCase() + ' · ' + catalog[id].title + ' →';
          box.append(link);
        }
        if (!box.children.length) box.textContent = '还没有记录，去学习路线选一课吧。';
      }
    }
    render();
    $('#backup').onclick = () => {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([JSON.stringify({version:1, records:data})],{type:'application/json'}));
      link.download = 'mcai-learning.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    };
    $('#restore').onchange = async e => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        if (file.size > 1000000) throw Error();
        const records = validate(JSON.parse(await file.text()),catalog);
        if (confirm('用备份替换当前学习记录？') && persist(key, records)) {
          data = records;
          render();
          $('#notice').textContent = '已恢复学习记录';
        }
      } catch { $('#notice').textContent = '备份无效，原记录已保留'; }
      e.target.value = '';
    };
    $('#reset').onclick = () => {
      if (confirm('清除本机学习记录？建议先导出备份。') && persist(key, {})) {
        data = {};
        render();
        $('#notice').textContent = '学习记录已清除';
      }
    };
  }
  dashboard().catch(() => { $('#notice').textContent = '课程清单加载失败，请刷新。'; });
})();
