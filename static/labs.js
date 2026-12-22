(async () => {
  const $ = selector => document.querySelector(selector);
  const engine = $('#engine');
  let wasm, timer;
  try {
    const response = await fetch('/labs.wasm?v=7');
    wasm = (await WebAssembly.instantiate(await response.arrayBuffer())).instance.exports;
  } catch {
    engine.textContent = '实验引擎加载失败，请刷新页面或查看下方 Rust 源码。';
    return;
  }
  const encoder = new TextEncoder();
  function inspect(text, topic) {
    const bytes = encoder.encode(text);
    const pointer = wasm.input(bytes.length);
    const data = new Uint8Array(wasm.memory.buffer, pointer, bytes.length);
    data.set(bytes);
    const result = wasm.inspect(+topic);
    data.fill(0);
    return result;
  }
  function draw(batch, count) {
    const ctx = $('canvas').getContext('2d');
    const perRow = Math.ceil(64 / batch);
    for (let i = 0; i < 512; i++) {
      const x = i % 64, y = Math.floor(i / 64);
      const group = y * perRow + Math.floor(x / batch);
      ctx.fillStyle = group >= count ? '#233954' : group % 2 ? '#ff934c' : '#53bbfa';
      ctx.fillRect(x * 12, y * 12, 11, 11);
    }
    $('#step').textContent = count + ' / ' + wasm.writes(batch) + ' 次';
  }
  $('#play').onclick = () => {
    clearInterval(timer);
    const batch = +$('#batch').value, total = wasm.writes(batch);
    let count = 0;
    draw(batch, count);
    timer = setInterval(() => {
      draw(batch, ++count);
      if (count >= total) clearInterval(timer);
    }, Math.max(12, 1800 / total));
  };
  const calculate = {
    'ai-001'() {
      const flags = inspect($('textarea').value, false);
      const rows = ['项目范围','验证命令','修改边界','验收标准'].map((label,i) =>
        ((flags >> i) & 1 ? '✓ 已识别 ' : '○ 待核对 ') + label);
      if (flags & 16) rows.push('注意 · 有模糊措辞');
      if (flags & 32) rows.push('注意 · 有重复行');
      return rows.join('\n');
    },
    'rs-001'() {
      const dims = [$('#fw'), $('#fh')];
      if (dims.some(n => !n.value || !n.validity.valid)) return '宽高请输入 1 到 16384 的整数';
      const bytes = wasm.frame(+dims[0].value, +dims[1].value, +$('#format').value);
      return '单帧 ' + bytes + ' B · ' + (bytes / 1024) + ' KiB\n合计 ' + bytes * +$('#buffers').value / 1024 + ' KiB';
    },
    'er-001'() {
      clearInterval(timer);
      const batch = +$('#batch').value, writes = wasm.writes(batch);
      draw(batch, writes);
      return '每批 ' + batch + ' 像素 · 暂存 ' + batch * 2 + ' B · 每行 ' + writes / 8 + ' 次 · 整帧 ' + writes + ' 次';
    },
    'os-001'() {
      const text = $('#topic').value;
      return encoder.encode(text).length + ' B · ' + ['具体主题名有效','主题名不能为空','超过 512 字节','不能包含 +、# 或空字符'][inspect(text,true)];
    }
  };
  const lessons = await (await fetch('/lessons.json')).json();
  for (const [id, run] of Object.entries(calculate)) {
    const panel = document.getElementById(id);
    const output = document.createElement('output');
    const link = document.createElement('a');
    link.href = lessons[id].url;
    link.textContent = '阅读 ' + id.toUpperCase() + ' 教程 →';
    const done = document.createElement('button');
    done.dataset.lab = id;
    const tools = document.createElement('div');
    tools.className = 'tools';
    tools.append(done, link);
    panel.querySelector('.lab-result').before(output);
    panel.append(tools);
    panel.oninput = () => { output.textContent = run(); };
    panel.oninput();
  }
  window.dispatchEvent(new Event('labs-ready'));
  engine.textContent = 'Rust / WASM · 本地运行中';
})().catch(() => { document.querySelector('#engine').textContent = '实验初始化失败，请重新加载。'; });
