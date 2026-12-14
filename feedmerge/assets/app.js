/* FeedMerge 轻量交互：深浅主题切换、简报筛选、来源筛选、日期跳转、/ 聚焦搜索 */
(() => {
  const THEME_KEY = 'feedmerge-theme';
  const root = document.documentElement;
  const toggleBtn = document.querySelector('[data-theme-toggle]');

  /* 深浅主题：按钮图标与提示始终指向点击后切换到的模式 */
  const applyTheme = (theme) => {
    root.dataset.theme = theme;
    if (toggleBtn) {
      const label = theme === 'dark' ? '切换到浅色模式' : '切换到深色模式';
      toggleBtn.setAttribute('aria-label', label);
      toggleBtn.setAttribute('title', label);
    }
  };

  if (toggleBtn) {
    applyTheme(root.dataset.theme === 'dark' ? 'dark' : 'light');
    toggleBtn.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try {
        localStorage.setItem(THEME_KEY, next);
      } catch (error) {
        // 隐私模式下可能禁止写入，本次会话内仍可切换
      }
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
      const query = digestSearch.value.trim().toLowerCase();
      let visible = 0;
      for (const item of digestItems) {
        const match = !query || (item.dataset.search || '').toLowerCase().includes(query);
        item.classList.toggle('is-hidden', !match);
        if (match) visible += 1;
      }
      if (digestStatus) {
        digestStatus.textContent = query
          ? `匹配 ${visible} / ${digestItems.length} 条`
          : `共 ${digestItems.length} 条`;
      }
      if (digestEmpty) {
        digestEmpty.classList.toggle('is-hidden', visible > 0);
      }
    });
  }

  /* 订阅来源：分类、失败状态与关键词组合筛选，空分组整体隐藏 */
  const sourceSearch = document.querySelector('[data-source-search]');
  const sourceGroups = Array.from(document.querySelectorAll('[data-source-group]'));
  const modeButtons = Array.from(document.querySelectorAll('[data-mode-filter]'));
  const sourceStatus = document.querySelector('[data-source-status]');
  const sourceEmpty = document.querySelector('[data-source-empty]');
  const sourceTable = document.querySelector('.sources-table');

  if (sourceGroups.length > 0) {
    const total = sourceGroups.reduce(
      (sum, group) => sum + group.querySelectorAll('[data-source-row]').length,
      0,
    );
    let activeMode = 'all';

    const updateSources = () => {
      const query = sourceSearch ? sourceSearch.value.trim().toLowerCase() : '';
      let visible = 0;
      for (const group of sourceGroups) {
        let shown = 0;
        for (const row of group.querySelectorAll('[data-source-row]')) {
          const modeOk = activeMode === 'all'
            || (activeMode === 'failed' ? row.dataset.health === 'failed' : row.dataset.mode === activeMode);
          const textOk = !query || (row.dataset.search || '').toLowerCase().includes(query);
          const show = modeOk && textOk;
          row.classList.toggle('is-hidden', !show);
          if (show) shown += 1;
        }
        group.classList.toggle('is-hidden', shown === 0);
        visible += shown;
      }
      if (sourceStatus) {
        sourceStatus.textContent = `显示 ${visible} / ${total} 个来源`;
      }
      if (sourceEmpty) {
        sourceEmpty.classList.toggle('is-hidden', visible > 0);
      }
      if (sourceTable) {
        sourceTable.classList.toggle('is-filtered', activeMode !== 'all' || query !== '');
      }
    };

    for (const button of modeButtons) {
      button.addEventListener('click', () => {
        activeMode = button.dataset.modeFilter || 'all';
        for (const other of modeButtons) {
          other.classList.toggle('is-active', other === button);
        }
        updateSources();
      });
    }
    if (sourceSearch) {
      sourceSearch.addEventListener('input', updateSources);
    }
  }

  /* 移动端历史简报下拉跳转 */
  const dayJump = document.querySelector('[data-day-jump]');
  if (dayJump) {
    dayJump.addEventListener('change', () => {
      window.location.href = dayJump.value;
    });
  }

  /* 按 / 聚焦当前页面的搜索框 */
  document.addEventListener('keydown', (event) => {
    if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey) return;
    const input = document.querySelector('[data-digest-search], [data-source-search]');
    if (!input || document.activeElement === input) return;
    event.preventDefault();
    input.focus();
  });

  /* 左右栏拖拽拉升宽度（双击恢复默认） */
  const setupRailResize = (rail, cssVar, storageKey, defaultWidth, isLeft) => {
    if (!rail) return;
    const root = document.documentElement;
    try {
      const saved = Number(localStorage.getItem(storageKey) || '');
      if (saved >= 140 && saved <= 380) root.style.setProperty(cssVar, `${saved}px`);
    } catch { /* ignore */ }
    const handle = document.createElement('div');
    handle.className = 'rail-resizer';
    handle.title = '拖动调整侧栏宽度（双击恢复默认）';
    rail.appendChild(handle);
    handle.addEventListener('dblclick', () => {
      root.style.setProperty(cssVar, `${defaultWidth}px`);
      try { localStorage.setItem(storageKey, String(defaultWidth)); } catch { /* ignore */ }
    });
    handle.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      const startX = e.clientX;
      const startW = rail.getBoundingClientRect().width;
      handle.classList.add('is-resizing');
      document.body.classList.add('is-resizing-rail');
      const onMove = (ev) => {
        const delta = isLeft ? (ev.clientX - startX) : (startX - ev.clientX);
        const next = Math.round(Math.min(380, Math.max(140, startW + delta)));
        root.style.setProperty(cssVar, `${next}px`);
      };
      const onUp = () => {
        handle.classList.remove('is-resizing');
        document.body.classList.remove('is-resizing-rail');
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        const current = Math.round(rail.getBoundingClientRect().width);
        try { localStorage.setItem(storageKey, String(current)); } catch { /* ignore */ }
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });
  };
  setupRailResize(document.querySelector('.archive-sidebar'), '--rail-left', 'fm-rail-left', 184, true);
  setupRailResize(document.querySelector('.right-rail'), '--rail-right', 'fm-rail-right', 210, false);
})();
