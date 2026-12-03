/* main.js — public portfolio behaviour.
   Every feature is opt-in through data-attributes, so templates stay declarative. */
(() => {
  'use strict';

  const $ = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));
  const html = document.documentElement;
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const css = (name) => getComputedStyle(html).getPropertyValue(name).trim();

  /** Run `cb(el)` the first time each element enters the viewport. */
  const onVisible = (els, cb, threshold = 0.25) => {
    if (!els.length) return;
    if (!('IntersectionObserver' in window)) { els.forEach(cb); return; }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) { cb(entry.target); io.unobserve(entry.target); }
      });
    }, { threshold });
    els.forEach((el) => io.observe(el));
  };

  /* ---------- Loader ---------- */
  function initLoader() {
    const loader = $('#loader');
    const done = () => {
      html.classList.add('is-ready');
      if (!loader) return;
      loader.classList.add('is-done');
      setTimeout(() => loader.remove(), 700);
    };
    if (!loader) return done();
    const start = performance.now();
    const finish = () => setTimeout(done, Math.max(0, 550 - (performance.now() - start)));
    if (document.readyState === 'complete') finish(); else window.addEventListener('load', finish);
    setTimeout(done, 4000); // never block the page on a slow CDN
  }

  /* ---------- Page transitions (GSAP curtain) ---------- */
  function initTransitions() {
    const curtain = $('.page-curtain');
    const clear = () => {
      html.classList.remove('pf-nav');
      try { sessionStorage.removeItem('pf-nav'); } catch (e) { /* ignore */ }
    };
    if (!curtain || !window.gsap || reduce) { clear(); return; }

    if (html.classList.contains('pf-nav')) {
      gsap.to(curtain, {
        yPercent: -100, duration: 0.7, ease: 'power4.inOut',
        onComplete: () => { clear(); gsap.set(curtain, { yPercent: 100 }); },
      });
      setTimeout(clear, 3500);
    } else {
      gsap.set(curtain, { yPercent: 100 });
    }

    window.addEventListener('pageshow', (e) => {
      if (e.persisted) { clear(); curtain.style.visibility = ''; gsap.set(curtain, { yPercent: 100 }); }
    });

    document.addEventListener('click', (e) => {
      const a = e.target.closest('a[href]');
      if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if ((a.target && a.target !== '_self') || a.hasAttribute('download') || a.hasAttribute('data-no-transition')) return;
      let url;
      try { url = new URL(a.href, location.href); } catch (err) { return; }
      if (!/^https?:$/.test(url.protocol) || url.origin !== location.origin) return;
      if (url.pathname === location.pathname && url.search === location.search) return;
      e.preventDefault();
      try { sessionStorage.setItem('pf-nav', '1'); } catch (err) { /* ignore */ }
      curtain.style.visibility = 'visible';
      gsap.fromTo(curtain, { yPercent: 100 }, {
        yPercent: 0, duration: 0.55, ease: 'power3.inOut',
        onComplete: () => { location.href = a.href; },
      });
    });
  }

  /* ---------- Scroll progress, sticky nav, back-to-top ---------- */
  function initScroll() {
    const nav = $('#site-nav');
    const bar = $('#scroll-progress');
    const top = $('.to-top');
    let ticking = false;
    const update = () => {
      const y = window.scrollY;
      const max = html.scrollHeight - window.innerHeight;
      if (nav) nav.classList.toggle('is-scrolled', y > 12);
      if (bar) bar.style.transform = `scaleX(${max > 0 ? Math.min(y / max, 1) : 0})`;
      if (top) top.classList.toggle('is-on', y > 600);
      ticking = false;
    };
    window.addEventListener('scroll', () => {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    update();
    if (top) top.addEventListener('click', () => window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' }));
  }

  /* ---------- Mobile navigation ---------- */
  function initNav() {
    const toggle = $('.nav-toggle');
    const menu = $('#nav-menu');
    if (!toggle || !menu) return;
    const setOpen = (open) => {
      document.body.classList.toggle('nav-open', open);
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    };
    toggle.addEventListener('click', () => setOpen(!document.body.classList.contains('nav-open')));
    menu.addEventListener('click', (e) => { if (e.target.closest('a')) setOpen(false); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && document.body.classList.contains('nav-open')) {
        setOpen(false);
        toggle.focus();
      }
    });
    window.matchMedia('(min-width: 992px)').addEventListener('change', (e) => { if (e.matches) setOpen(false); });
  }

  /* ---------- Custom cursor ---------- */
  function initCursor() {
    if (reduce || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    const dot = $('.cursor-dot');
    const ring = $('.cursor-ring');
    if (!dot || !ring) return;
    html.classList.add('has-cursor');
    let x = 0, y = 0, rx = 0, ry = 0;
    window.addEventListener('pointermove', (e) => {
      x = e.clientX; y = e.clientY;
      dot.style.transform = `translate3d(${x}px, ${y}px, 0)`;
    }, { passive: true });
    const loop = () => {
      rx += (x - rx) * 0.18; ry += (y - ry) * 0.18;
      ring.style.transform = `translate3d(${rx}px, ${ry}px, 0)`;
      requestAnimationFrame(loop);
    };
    loop();
    document.addEventListener('pointerover', (e) => {
      html.classList.toggle('cursor-hover', !!e.target.closest('a, button, [role="button"], input, textarea, select, summary, label'));
    });
  }

  /* ---------- Animated constellation background ---------- */
  function initConstellation() {
    const canvas = $('#bg-canvas');
    if (!canvas || reduce) return;
    const ctx = canvas.getContext('2d');
    let w, h, pts = [], raf;
    let rgb = css('--node') || '124, 92, 255';
    document.addEventListener('themechange', () => { rgb = css('--node') || '124, 92, 255'; });
    const resize = () => {
      w = canvas.width = window.innerWidth;
      h = canvas.height = window.innerHeight;
      const n = Math.min(70, Math.floor((w * h) / 22000));
      pts = Array.from({ length: n }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        vx: (Math.random() - 0.5) * 0.25, vy: (Math.random() - 0.5) * 0.25,
      }));
    };
    const draw = () => {
      ctx.clearRect(0, 0, w, h);
      for (const p of pts) {
        p.x += p.vx; p.y += p.vy;
        if (p.x < 0 || p.x > w) p.vx *= -1;
        if (p.y < 0 || p.y > h) p.vy *= -1;
        ctx.fillStyle = `rgba(${rgb}, .6)`;
        ctx.beginPath(); ctx.arc(p.x, p.y, 1.4, 0, Math.PI * 2); ctx.fill();
      }
      for (let i = 0; i < pts.length; i++) {
        for (let j = i + 1; j < pts.length; j++) {
          const dx = pts[i].x - pts[j].x, dy = pts[i].y - pts[j].y, d = dx * dx + dy * dy;
          if (d < 14000) {
            ctx.strokeStyle = `rgba(${rgb}, ${0.16 * (1 - d / 14000)})`;
            ctx.beginPath(); ctx.moveTo(pts[i].x, pts[i].y); ctx.lineTo(pts[j].x, pts[j].y); ctx.stroke();
          }
        }
      }
      raf = requestAnimationFrame(draw);
    };
    let t;
    window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(resize, 200); });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) cancelAnimationFrame(raf); else draw();
    });
    resize(); draw();
  }

  /* ---------- Typed role rotator ---------- */
  function initTyped() {
    $$('[data-typed]').forEach((el) => {
      const source = document.getElementById(el.dataset.typed);
      let roles = [];
      try { roles = JSON.parse(source.textContent); } catch (e) { /* fall back to static text */ }
      if (!Array.isArray(roles) || !roles.length) return;
      if (reduce) { el.textContent = roles[0]; return; }
      let i = 0, j = 0, deleting = false;
      const tick = () => {
        const word = String(roles[i]);
        el.textContent = word.slice(0, j);
        if (!deleting && j === word.length) { deleting = true; setTimeout(tick, 1600); return; }
        if (deleting && j === 0) { deleting = false; i = (i + 1) % roles.length; }
        j += deleting ? -1 : 1;
        setTimeout(tick, deleting ? 35 : 75);
      };
      tick();
    });
  }

  /* ---------- Animated counters & skill meters ---------- */
  function initCounters() {
    onVisible($$('[data-count]'), (el) => {
      const end = Number(el.dataset.count) || 0;
      const suffix = el.dataset.suffix || '';
      if (reduce) { el.textContent = end + suffix; return; }
      const t0 = performance.now(), dur = 1400;
      const step = (t) => {
        const p = Math.min((t - t0) / dur, 1);
        el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3))) + suffix;
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  }
  const initMeters = () => onVisible($$('.meter'), (el) => el.classList.add('is-visible'), 0.4);

  /* ---------- Category filters (skills, projects) ---------- */
  function initFilters() {
    $$('[data-filter-bar]').forEach((bar) => {
      const grid = $(bar.dataset.target);
      if (!grid) return;
      const items = $$('[data-category]', grid);
      const empty = $('[data-filter-empty]', grid.parentElement);
      bar.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-filter]');
        if (!btn) return;
        const wanted = btn.dataset.filter;
        $$('[data-filter]', bar).forEach((b) => {
          const on = b === btn;
          b.classList.toggle('is-active', on);
          b.setAttribute('aria-pressed', String(on));
        });
        let shown = 0;
        items.forEach((item) => {
          const cats = (item.dataset.category || '').split(/\s+/);
          const match = wanted === 'all' || cats.includes(wanted);
          item.hidden = !match;
          if (match) {
            shown++;
            item.classList.add('aos-animate');
            item.classList.remove('filter-in');
            void item.offsetWidth; // restart the CSS animation
            item.classList.add('filter-in');
          }
        });
        if (empty) empty.hidden = shown !== 0;
        $$('.meter', grid).forEach((m) => m.classList.add('is-visible'));
      });
    });
  }

  /* ---------- Card spotlight ---------- */
  function initSpotlight() {
    document.addEventListener('pointermove', (e) => {
      const card = e.target.closest && e.target.closest('.card-x');
      if (!card) return;
      const r = card.getBoundingClientRect();
      card.style.setProperty('--mx', `${e.clientX - r.left}px`);
      card.style.setProperty('--my', `${e.clientY - r.top}px`);
    }, { passive: true });
  }

  /* ---------- Interactive terminal ---------- */
  function initTerminal() {
    $$('[data-terminal]').forEach((term) => {
      const out = $('[data-terminal-output]', term);
      const input = $('[data-terminal-input]', term);
      const d = term.dataset;
      const list = (s) => (s || '').split('|').map((v) => v.trim()).filter(Boolean);
      const history = [];
      let hi = 0;

      const print = (text, cls) => {
        const p = document.createElement('p');
        if (cls) p.className = cls;
        p.textContent = text;
        out.appendChild(p);
        out.scrollTop = out.scrollHeight;
      };
      const echo = (cmd) => {
        const p = document.createElement('p');
        p.className = 't-cmd';
        const s = document.createElement('span');
        s.textContent = '$ ';
        p.append(s, cmd);
        out.appendChild(p);
      };

      const commands = {
        help: () => ['Available commands:', '  whoami     who I am', '  projects   things I have built', '  skills     my core stack',
          '  contact    how to reach me', '  theme      switch light / dark', '  clear      clear the screen'],
        whoami: () => [`${d.name} — ${d.role}`, d.location].filter(Boolean),
        projects: () => list(d.projects).map((p, i) => `${i + 1}. ${p}`),
        skills: () => list(d.skills).length ? [list(d.skills).join(' · ')] : [],
        contact: () => [d.email && `email     ${d.email}`, d.github && `github    ${d.github}`, d.linkedin && `linkedin  ${d.linkedin}`].filter(Boolean),
        theme: () => { PF.setTheme(PF.theme() === 'dark' ? 'light' : 'dark'); return [`theme → ${PF.theme()}`]; },
        clear: () => { out.textContent = ''; return null; },
        'sudo hire-me': () => ['[sudo] permission granted ✓', 'Great choice — run `contact` and say hello.'],
      };

      const run = (raw) => {
        const cmd = raw.trim().toLowerCase().replace(/\s+/g, ' ');
        if (!cmd) return;
        echo(raw.trim());
        history.push(raw.trim());
        hi = history.length;
        const fn = commands[cmd];
        if (!fn) { print(`command not found: ${cmd} — try 'help'`, 't-err'); return; }
        const lines = fn();
        if (lines === null) return;
        if (!lines.length) print('(nothing to show yet)', 't-dim');
        lines.forEach((l) => print(l));
      };

      print(`Welcome to ${d.name || 'my'}’s terminal. Type 'help' to get started.`, 't-dim');
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') { run(input.value); input.value = ''; }
        else if (e.key === 'ArrowUp' && history.length) { e.preventDefault(); hi = Math.max(0, hi - 1); input.value = history[hi] || ''; }
        else if (e.key === 'ArrowDown' && history.length) { e.preventDefault(); hi = Math.min(history.length, hi + 1); input.value = history[hi] || ''; }
      });
      term.addEventListener('click', (e) => {
        const quick = e.target.closest('[data-terminal-cmd]');
        if (quick) run(quick.dataset.terminalCmd);
        else if (!window.getSelection().toString()) input.focus({ preventScroll: true });
      });
    });
  }

  /* ---------- Contact helpers: copy buttons + mailto composer ---------- */
  function initContact() {
    document.addEventListener('click', async (e) => {
      const btn = e.target.closest('[data-copy]');
      if (!btn) return;
      const text = btn.dataset.copy;
      try { await navigator.clipboard.writeText(text); }
      catch (err) {
        const ta = document.createElement('textarea');
        ta.value = text; document.body.appendChild(ta); ta.select();
        document.execCommand('copy'); ta.remove();
      }
      PF.toast('Copied to clipboard');
    });
    document.addEventListener('submit', (e) => {
      const form = e.target.closest('form[data-mailto]');
      if (!form) return;
      e.preventDefault();
      if (!form.checkValidity()) { form.reportValidity(); return; }
      const fd = new FormData(form);
      const subject = encodeURIComponent(fd.get('subject') || 'Hello');
      const body = encodeURIComponent(`${fd.get('message')}\n\n— ${fd.get('name')} (${fd.get('email')})`);
      PF.toast('Opening your email app…');
      window.location.href = `mailto:${form.dataset.mailto}?subject=${subject}&body=${body}`;
    });
  }

  /* ---------- Gallery lightbox (native <dialog>) ---------- */
  function initLightbox() {
    const dlg = $('#lightbox');
    if (!dlg || typeof dlg.showModal !== 'function') return;
    const img = $('img', dlg);
    const cap = $('figcaption', dlg);
    $$('[data-lightbox]').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault();
      img.src = a.href;
      img.alt = a.dataset.alt || '';
      cap.textContent = a.dataset.caption || '';
      dlg.showModal();
    }));
    dlg.addEventListener('click', (e) => {
      if (e.target === dlg || e.target.closest('[data-close]')) dlg.close();
    });
  }

  /* ---------- Skills radar chart (Chart.js) ---------- */
  function initSkillChart() {
    const canvas = $('#skill-radar');
    const source = $('#skill-chart-data');
    if (!canvas || !source || !window.Chart) return;
    let data;
    try { data = JSON.parse(source.textContent); if (typeof data === 'string') data = JSON.parse(data); } catch (e) { return; }
    if (!data || !Array.isArray(data.labels) || !data.labels.length) return;
    let chart;
    const build = () => {
      if (chart) chart.destroy();
      const muted = css('--muted'), grid = css('--border-strong');
      chart = new Chart(canvas, {
        type: 'radar',
        data: {
          labels: data.labels,
          datasets: [{
            label: 'Average proficiency', data: data.values, borderColor: '#7c5cff', borderWidth: 2,
            backgroundColor: 'rgba(124, 92, 255, .25)', pointBackgroundColor: '#22d3ee', pointRadius: 4,
          }],
        },
        options: {
          responsive: true, maintainAspectRatio: false, animation: { duration: reduce ? 0 : 1200 },
          plugins: { legend: { display: false } },
          scales: { r: {
            min: 0, max: 100, ticks: { display: false, stepSize: 25 },
            grid: { color: grid }, angleLines: { color: grid },
            pointLabels: { color: muted, font: { size: 12, family: css('--font-body') } },
          } },
        },
      });
    };
    onVisible([canvas], build, 0.2);
    document.addEventListener('themechange', () => { if (chart) build(); });
  }

  /* ---------- GSAP intro + parallax, AOS ---------- */
  function initMotion() {
    if (window.AOS && !reduce) {
      AOS.init({ duration: 750, easing: 'ease-out-cubic', once: true, offset: 60 });
      html.classList.add('aos-ready');
    }
    if (!window.gsap || reduce) return;
    if (window.ScrollTrigger) gsap.registerPlugin(ScrollTrigger);
    const items = $$('[data-hero-item]');
    if (items.length) {
      gsap.from(items, { y: 34, opacity: 0, duration: 0.9, ease: 'power3.out', stagger: 0.1, delay: 0.55, clearProps: 'transform,opacity' });
    }
    if (window.ScrollTrigger) {
      $$('[data-parallax]').forEach((el) => {
        gsap.to(el, {
          yPercent: Number(el.dataset.parallax) || -8, ease: 'none',
          scrollTrigger: { trigger: el, start: 'top bottom', end: 'bottom top', scrub: true },
        });
      });
    }
  }

  /* ---------- Magnetic micro-interactions ---------- */
  function initMagnetic() {
    if (reduce || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    $$('.btn-x--primary, .icon-link').forEach((el) => {
      el.addEventListener('pointermove', (e) => {
        const r = el.getBoundingClientRect();
        const dx = (e.clientX - (r.left + r.width / 2)) * 0.18;
        const dy = (e.clientY - (r.top + r.height / 2)) * 0.18;
        el.style.transform = `translate3d(${dx}px, ${dy}px, 0)`;
      });
      el.addEventListener('pointerleave', () => {
        el.style.transform = '';
      });
    });
  }

  /* ---------- Boot ---------- */
  initLoader();
  initTransitions();
  initScroll();
  initNav();
  initCursor();
  initMagnetic();
  initConstellation();
  initTyped();
  initCounters();
  initMeters();
  initFilters();
  initSpotlight();
  initTerminal();
  initContact();
  initLightbox();
  initSkillChart();
  initMotion();
})();
