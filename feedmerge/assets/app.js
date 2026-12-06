/* FeedMerge 轻量交互：深浅主题切换、简报关键词筛选、订阅源状态筛选 */
(() => {
  const THEME_KEY = 'feedmerge-theme';
  const root = document.documentElement;
  const toggleBtn = document.querySelector('[data-theme-toggle]');

  const applyTheme = (theme) => {
    root.dataset.theme = theme;
    if (toggleBtn) {
      const next = theme === 'dark' ? 'light' : 'dark';
      toggleBtn.setAttribute('aria-label', next === 'dark' ? '切换到深色模式' : '切换到浅色模式');
      toggleBtn.setAttribute('title', next === 'dark' ? '切换到深色模式' : '切换到浅色模式');
      toggleBtn.dataset.currentTheme = theme;
    }
  };

  if (toggleBtn) {
    applyTheme(root.dataset.theme || 'light');
    toggleBtn.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      localStorage.setItem(THEME_KEY, next);
      applyTheme(next);
    });
  }

  /* 每日简报即时筛选 */
  const digestSearch = document.querySelector('[data-digest-search]');
  const digestItems = Array.from(document.querySelectorAll('[data-digest-item]'));
  const digestStatus = document.querySelector('[data-filter-status]');
  const digestEmpty = document.querySelector('[data-filter-empty]');

  if (digestSearch && digestItems.length > 0) {
    digestSearch.addEventListener('input', () => {
      const q = digestSearch.value.trim().toLowerCase();
      let visible = 0;
      for (const el of digestItems) {
        const hay = (el.dataset.search || '').toLowerCase();
        const match = !q || hay.includes(q);
        el.classList.toggle('is-hidden', !match);
        if (match) visible += 1;
      }
      if (digestStatus) {
        digestStatus.textContent = q ? `匹配 ${visible} / ${digestItems.length} 条` : `共 ${digestItems.length} 条`;
      }
      if (digestEmpty) {
        digestEmpty.classList.toggle('is-hidden', visible > 0);
      }
    });
  }

  /* 订阅来源搜索与分类筛选 */
  const sourceSearch = document.querySelector('[data-source-search]');
  const sourceRows = Array.from(document.querySelectorAll('[data-source-row]'));
  const modeButtons = Array.from(document.querySelectorAll('[data-mode-filter]'));
  const sourceStatus = document.querySelector('[data-source-status]');
  const sourceEmpty = document.querySelector('[data-source-empty]');

  if (sourceRows.length > 0) {
    let activeMode = 'all';

    const updateSources = () => {
      const q = sourceSearch ? sourceSearch.value.trim().toLowerCase() : '';
      let visible = 0;
      for (const row of sourceRows) {
        const modeOk = activeMode === 'all' || row.dataset.mode === activeMode;
        const textOk = !q || (row.dataset.search || '').toLowerCase().includes(q);
        const show = modeOk && textOk;
        row.classList.toggle('is-hidden', !show);
        if (show) visible += 1;
      }
      if (sourceStatus) {
        sourceStatus.textContent = `显示 ${visible} / ${sourceRows.length} 个来源`;
      }
      if (sourceEmpty) {
        sourceEmpty.classList.toggle('is-hidden', visible > 0);
      }
    };

    for (const btn of modeButtons) {
      btn.addEventListener('click', () => {
        activeMode = btn.dataset.modeFilter || 'all';
        for (const other of modeButtons) {
          other.classList.toggle('is-active', other === btn);
        }
        updateSources();
      });
    }
    if (sourceSearch) {
      sourceSearch.addEventListener('input', updateSources);
    }
  }
})();
