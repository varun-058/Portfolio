/* theme.js — shared by the public site and the admin panel.
   Theme toggle (dark/light), Lucide icon bootstrap and a tiny toast helper. */
(() => {
  'use strict';
  const root = document.documentElement;
  const KEY = 'pf-theme';
  const current = () => root.getAttribute('data-theme') || 'dark';

  const apply = (theme) => {
    root.setAttribute('data-theme', theme);
    root.setAttribute('data-bs-theme', theme);
    document.querySelectorAll('[data-theme-toggle]').forEach((btn) => {
      btn.setAttribute('aria-pressed', String(theme === 'light'));
      btn.setAttribute('aria-label', theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme');
    });
  };

  const set = (theme) => {
    try { localStorage.setItem(KEY, theme); } catch (e) { /* storage unavailable */ }
    apply(theme);
    document.dispatchEvent(new CustomEvent('themechange', { detail: { theme } }));
  };

  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-theme-toggle]')) set(current() === 'dark' ? 'light' : 'dark');
  });

  let toastTimer;
  const toast = (message) => {
    let el = document.querySelector('.pf-toast');
    if (!el) {
      el = document.createElement('div');
      el.className = 'pf-toast';
      el.setAttribute('role', 'status');
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    el.textContent = message;
    requestAnimationFrame(() => el.classList.add('is-on'));
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('is-on'), 2400);
  };

  window.PF = Object.assign(window.PF || {}, {
    theme: current,
    setTheme: set,
    toast,
    icons: () => { if (window.lucide) window.lucide.createIcons(); },
  });

  apply(current());
  window.PF.icons();
})();
