/* admin.js — admin console behaviour (frontend only; no data is persisted here).
   Forms post to the Django views the backend developer wires up. */
(() => {
  'use strict';

  const $ = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  /* ---------- Sidebar (mobile) ---------- */
  function initSidebar() {
    const toggle = $('[data-sidebar-toggle]');
    const setOpen = (open) => {
      document.body.classList.toggle('sidebar-open', open);
      if (toggle) toggle.setAttribute('aria-expanded', String(open));
    };
    if (toggle) toggle.addEventListener('click', () => setOpen(!document.body.classList.contains('sidebar-open')));
    document.addEventListener('click', (e) => { if (e.target.closest('[data-sidebar-close]')) setOpen(false); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setOpen(false); });
  }

  /* ---------- Table search / filter / counter ---------- */
  function initTables() {
    const tables = new Set();
    $$('[data-table-search], [data-table-filter], [data-table-count]').forEach((el) => {
      const sel = el.dataset.tableSearch || el.dataset.tableFilter || el.dataset.tableCount;
      const table = sel && $(sel);
      if (table) tables.add(table);
    });
    tables.forEach((table) => {
      const id = `#${table.id}`;
      const search = $(`[data-table-search="${id}"]`);
      const filter = $(`[data-table-filter="${id}"]`);
      const count = $(`[data-table-count="${id}"]`);
      const none = $('[data-no-results]', table);
      const rows = $$('tbody tr', table).filter((r) => !r.hasAttribute('data-no-results'));
      const apply = () => {
        const q = ((search && search.value) || '').trim().toLowerCase();
        const f = ((filter && filter.value) || '').trim().toLowerCase();
        const col = filter ? Number(filter.dataset.col) : -1;
        let shown = 0;
        rows.forEach((row) => {
          const okQ = !q || row.textContent.toLowerCase().includes(q);
          const cell = row.cells[col];
          const okF = !f || (cell && cell.textContent.trim().toLowerCase() === f);
          row.hidden = !(okQ && okF);
          if (!row.hidden) shown++;
        });
        if (none) none.hidden = shown !== 0;
        if (count) count.textContent = `${shown} of ${rows.length}`;
      };
      if (search) search.addEventListener('input', apply);
      if (filter) filter.addEventListener('change', apply);
      apply();
    });
  }

  /* ---------- Upload zones ---------- */
  function resetUpload(zone) {
    const prev = $('.upload-preview', zone);
    const list = $('.upload-files', zone);
    const err = $('.upload-error', zone);
    if (prev && zone._default !== undefined) prev.innerHTML = zone._default;
    if (list) list.textContent = '';
    if (err) err.hidden = true;
    window.PF.icons();
  }

  function initUploads() {
    $$('[data-upload]').forEach((zone) => {
      const input = $('input[type="file"]', zone);
      const prev = $('.upload-preview', zone);
      const list = $('.upload-files', zone);
      const err = $('.upload-error', zone);
      if (!input || !prev) return;
      zone._default = prev.innerHTML;
      const maxMb = Number(zone.dataset.maxMb) || 5;
      const accept = (input.accept || '').split(',').map((s) => s.trim().toLowerCase()).filter(Boolean);
      const okType = (f) => !accept.length || accept.some((a) => (
        a.endsWith('/*') ? f.type.startsWith(a.slice(0, -1)) : a.startsWith('.') ? f.name.toLowerCase().endsWith(a) : f.type === a));

      const show = (files) => {
        err.hidden = true; list.textContent = '';
        const bad = Array.from(files).find((f) => !okType(f) || f.size > maxMb * 1048576);
        if (bad) {
          input.value = '';
          err.textContent = !okType(bad) ? `“${bad.name}” is not an accepted file type.` : `“${bad.name}” is larger than ${maxMb} MB.`;
          err.hidden = false;
          return;
        }
        Array.from(files).forEach((f) => {
          const li = document.createElement('li');
          li.textContent = `${f.name} · ${Math.max(1, Math.round(f.size / 1024))} KB`;
          list.appendChild(li);
        });
        const first = files[0];
        if (first && !input.multiple) {
          if (first.type.startsWith('image/')) {
            prev.textContent = '';
            const img = new Image();
            img.alt = 'Selected image preview';
            img.src = URL.createObjectURL(first);
            prev.appendChild(img);
          } else {
            prev.innerHTML = '<i data-lucide="file-text"></i>';
            window.PF.icons();
          }
        }
      };
      input.addEventListener('change', () => show(input.files));
      ['dragenter', 'dragover'].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add('is-drag'); }));
      ['dragleave', 'drop'].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove('is-drag'); }));
      zone.addEventListener('drop', (e) => {
        if (e.dataTransfer && e.dataTransfer.files.length) { input.files = e.dataTransfer.files; show(input.files); }
      });
    });
  }

  /* ---------- Tag inputs ---------- */
  function initTags() {
    $$('[data-tags-input]').forEach((box) => {
      const chips = $('.tags-chips', box);
      const field = $('.tags-field', box);
      const hidden = $('input[type="hidden"]', box);
      let tags = [];
      const render = () => {
        chips.textContent = '';
        tags.forEach((tag, i) => {
          const chip = document.createElement('span');
          chip.className = 'tag-chip';
          chip.textContent = tag;
          const remove = document.createElement('button');
          remove.type = 'button';
          remove.setAttribute('aria-label', `Remove ${tag}`);
          remove.textContent = '×';
          remove.addEventListener('click', () => { tags.splice(i, 1); sync(); });
          chip.appendChild(remove);
          chips.appendChild(chip);
        });
      };
      const sync = () => { hidden.value = tags.join(','); render(); };
      const add = (value) => {
        const v = value.replace(/,/g, '').trim();
        if (v && !tags.includes(v)) { tags.push(v); sync(); }
        field.value = '';
      };
      box._reload = () => { tags = hidden.value.split(',').map((s) => s.trim()).filter(Boolean); render(); };
      field.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); add(field.value); }
        else if (e.key === 'Backspace' && !field.value && tags.length) { tags.pop(); sync(); }
      });
      field.addEventListener('blur', () => add(field.value));
      box.addEventListener('click', () => field.focus());
      box._reload();
    });
  }

  /* ---------- Range outputs ---------- */
  const syncRanges = (ctx = document) => $$('input[type="range"]', ctx).forEach((r) => {
    const out = r.closest('.range-field') && $('output', r.closest('.range-field'));
    if (out) out.textContent = `${r.value}%`;
  });

  /* ---------- Add / edit modals ---------- */
  function initItemModals() {
    $$('[data-item-modal]').forEach((modal) => {
      modal.addEventListener('show.bs.modal', (event) => {
        const btn = event.relatedTarget;
        const form = $('form', modal);
        if (!form) return;
        form.reset();
        form.classList.remove('was-validated');
        $$('[data-upload]', form).forEach(resetUpload);
        const edit = !!btn && btn.dataset.mode === 'edit';
        const title = $('[data-modal-title]', modal);
        if (title) title.textContent = (edit ? modal.dataset.editTitle : modal.dataset.addTitle) || title.textContent;
        const id = form.elements.object_id;
        if (id) id.value = edit ? (btn.dataset.id || '') : '';
        if (edit) {
          Object.entries(btn.dataset).forEach(([key, value]) => {
            if (!key.startsWith('field')) return;
            const name = key.slice(5).replace(/^./, (c) => c.toLowerCase());
            const el = form.elements[name];
            if (!el) return;
            if (el.type === 'checkbox') el.checked = value === 'true';
            else if (el.type !== 'file') el.value = value;
          });
          if (btn.dataset.previewUrl) {
            const zone = $('[data-upload]', form);
            const prev = zone && $('.upload-preview', zone);
            if (prev) { prev.textContent = ''; const img = new Image(); img.alt = 'Current image'; img.src = btn.dataset.previewUrl; prev.appendChild(img); }
          }
        }
        $$('[data-tags-input]', form).forEach((b) => b._reload());
        syncRanges(form);
      });
    });
  }

  /* ---------- Delete confirmation modal ---------- */
  function initDeleteModal() {
    const modal = $('#deleteModal');
    if (!modal) return;
    modal.addEventListener('show.bs.modal', (event) => {
      const btn = event.relatedTarget;
      if (!btn) return;
      const id = $('[name="delete_id"]', modal);
      const name = $('[data-delete-name]', modal);
      if (id) id.value = btn.dataset.deleteId || '';
      if (name) name.textContent = btn.dataset.deleteName || 'this item';
    });
  }

  /* ---------- Misc form helpers ---------- */
  function initForms() {
    document.addEventListener('submit', (e) => {
      const form = e.target.closest('form.needs-validation');
      if (form && !form.checkValidity()) {
        e.preventDefault(); e.stopPropagation();
        form.classList.add('was-validated');
        const first = form.querySelector(':invalid');
        if (first) first.focus();
      }
    }, true);

    document.addEventListener('input', (e) => {
      if (e.target.matches('input[type="range"]')) syncRanges(e.target.closest('form') || document);
    });

    document.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-toggle-password]');
      if (!btn) return;
      const input = $('input', btn.closest('.password-field'));
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
      btn.setAttribute('aria-pressed', String(show));
    });

    const source = $('[data-slug-source]');
    const target = $('[data-slug-target]');
    if (source && target) {
      let touched = !!target.value;
      target.addEventListener('input', () => { touched = true; });
      source.addEventListener('input', () => {
        if (touched) return;
        target.value = source.value.toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
      });
    }

    $$('[data-maxlength-counter]').forEach((field) => {
      const out = document.getElementById(field.dataset.maxlengthCounter);
      const update = () => { if (out) out.textContent = `${field.value.length} / ${field.maxLength}`; };
      field.addEventListener('input', update); update();
    });
  }

  /* ---------- Dashboard charts ---------- */
  function initCharts() {
    const source = $('#dashboard-chart-data');
    if (!source || !window.Chart) return;
    let data;
    try { data = JSON.parse(source.textContent); if (typeof data === 'string') data = JSON.parse(data); } catch (e) { return; }
    if (!data) return;
    const charts = [];
    const palette = ['#7c5cff', '#4f6bff', '#22d3ee', '#e879f9', '#fbbf24', '#34d399'];
    const build = () => {
      charts.splice(0).forEach((c) => c.destroy());
      const text = css('--muted'), grid = css('--border');
      const base = { responsive: true, maintainAspectRatio: false };
      const content = $('#chart-content');
      if (content && data.content) {
        charts.push(new Chart(content, {
          type: 'doughnut',
          data: { labels: data.content.labels, datasets: [{ data: data.content.values, backgroundColor: palette, borderColor: css('--bg-2'), borderWidth: 3 }] },
          options: { ...base, cutout: '66%', plugins: { legend: { position: 'bottom', labels: { color: text, usePointStyle: true, padding: 16 } } } },
        }));
      }
      const skills = $('#chart-skills');
      if (skills && data.skills) {
        charts.push(new Chart(skills, {
          type: 'bar',
          data: { labels: data.skills.labels, datasets: [{ label: 'Average level', data: data.skills.values, backgroundColor: 'rgba(124, 92, 255, .65)', borderRadius: 8, borderSkipped: false }] },
          options: {
            ...base, indexAxis: 'y', plugins: { legend: { display: false } },
            scales: {
              x: { min: 0, max: 100, ticks: { color: text }, grid: { color: grid } },
              y: { ticks: { color: text }, grid: { display: false } },
            },
          },
        }));
      }
    };
    build();
    document.addEventListener('themechange', build);
  }

  initSidebar();
  initTables();
  initUploads();
  initTags();
  initItemModals();
  initDeleteModal();
  initForms();
  initCharts();
  syncRanges();
})();
