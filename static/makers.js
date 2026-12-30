(() => {
  const modal = document.querySelector('#maker-play');
  if (!modal || typeof modal.showModal !== 'function') return;
  const frame = modal.querySelector('iframe');
  const close = modal.querySelector('[data-close-play]');
  let opener;
  function exit(event) {
    if (event.key !== 'Escape' || !modal.open || event.defaultPrevented) return;
    // 画板有自己的对话框，先让游戏处理这次退出。
    if (frame.contentDocument.querySelector('dialog[open]')) return;
    event.preventDefault();
    modal.close();
  }
  frame.addEventListener('load', () => {
    if (!modal.open || !frame.hasAttribute('src')) return;
    frame.contentWindow.addEventListener('keydown', exit);
    frame.focus();
  });
  for (const link of document.querySelectorAll('[data-play]')) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      opener = link;
      modal.querySelector('strong').textContent = link.dataset.play;
      modal.showModal();
      document.documentElement.classList.add('maker-playing');
      frame.setAttribute('src', link.getAttribute('href'));
    });
  }
  close.addEventListener('click', () => modal.close());
  modal.addEventListener('close', () => {
    frame.removeAttribute('src');
    document.documentElement.classList.remove('maker-playing');
    opener?.focus({preventScroll: true});
  });
})();
