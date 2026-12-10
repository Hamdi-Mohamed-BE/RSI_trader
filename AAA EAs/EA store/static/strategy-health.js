(() => {
  const root = document.querySelector('[data-health]');
  if (!root) return;
  const $ = (s, r = root) => r.querySelector(s);
  const $$ = (s, r = root) => [...r.querySelectorAll(s)];
  const el = (tag, attrs = {}, ...kids) => {
    const n = document.createElement(tag);
    Object.entries(attrs).forEach(([k, v]) => { if (k === 'text') n.textContent = v; else if (k === 'html') n.innerHTML = v; else if (v !== undefined && v !== null) n.setAttribute(k, v); });
    kids.flat().forEach((k) => k !== null && k !== undefined && n.append(k));
    return n;
  };
  const STATUS = {
    good: { label: 'Good', cls: 'st-good', icon: '<path d="M3.5 8.5 6.5 11.5 12.5 4.5"/>' },
    warning: { label: 'Warning', cls: 'st-warning', icon: '<path d="M8 2.5 14 13H2z"/><path d="M8 6.5v3"/><path d="M8 11.3v.2"/>' },
    critical: { label: 'Critical', cls: 'st-critical', icon: '<path d="M4 4l8 8M12 4l-8 8"/>' },
    insufficient: { label: 'Too few trades', cls: 'st-other', icon: '<circle cx="8" cy="8" r="5.5"/><path d="M8 5.5v3"/><path d="M8 10.6v.2"/>' },
    'no-ledger': { label: 'No ledger', cls: 'st-other', icon: '<path d="M3 8h10"/>' },
  };
  const pill = (status) => {
    const s = STATUS[status] || STATUS['no-ledger'];
    return el('span', { class: `health-pill ${s.cls}`, html: `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${s.icon}</svg>${s.label}` });
  };
  const assetOf = (sym) => (/^(USTEC|US500|US30|UK100|DE30)/.test(sym) ? 'nasdaq' : /^(XAU|XAG)/.test(sym) ? 'gold' : /^(BTC|ETH)/.test(sym) ? 'crypto' : 'fx');
  const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(v) ? '—' : Number(v).toFixed(d));
  const signed = (v, d = 1) => (v === null || v === undefined ? '—' : `${v > 0 ? '+' : ''}${Number(v).toFixed(d)}`);
  const ordinal = (p) => { const n = Math.round(p); const t = n % 100; const suf = t >= 11 && t <= 13 ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] || 'th'); return `${n}${suf}`; };
  const state = { board: null, filter: { status: 'all', asset: 'all', b1s: false }, open: null, propSlugs: new Set() };

  function meter(pct, kind) {
    // return: low percentile is bad (left zone red); drawdown: high percentile is bad (right zone red)
    const bar = el('div', { class: 'pct-meter', role: 'img', 'aria-label': `${pct === null || pct === undefined ? 'no' : ordinal(pct)} percentile` });
    const zones = kind === 'ret' ? [[0, 2.5, 'rgba(248,113,113,.55)'], [2.5, 10, 'rgba(251,191,36,.45)']] : [[90, 99, 'rgba(251,191,36,.45)'], [99, 100, 'rgba(248,113,113,.7)']];
    zones.forEach(([a, b, c]) => bar.append(el('span', { class: 'z', style: `left:${a}%;width:${b - a}%;background:${c}` })));
    if (pct !== null && pct !== undefined) bar.append(el('i', { style: `left:${Math.min(99, Math.max(1, pct))}%` }));
    return el('div', { class: 'pct-row' }, bar, el('span', { text: pct === null || pct === undefined ? '—' : ordinal(pct) }));
  }
  const worstDd = (r) => (r.windows || []).filter((w) => !w.skipped && w.n >= 20).reduce((m, w) => (m === null || w.dd_pct > m.dd_pct ? w : m), null);
  const win100 = (r) => (r.windows || []).filter((w) => !w.skipped).slice(-1)[0] || null;

  function renderCounts() {
    const c = state.board.counts;
    const tiles = [['good', 'Good health', 'Run them'], ['warning', 'Warning', 'Drawdown getting severe'], ['critical', 'Critical', 'Do not run'],
      ['other', 'Not scored', 'Too few trades / no ledger'], ['all', 'Strategies', 'Checked today']];
    const val = { good: c.good, warning: c.warning, critical: c.critical, other: (c.insufficient || 0) + (c['no-ledger'] || 0), all: state.board.strategies.length };
    $('[data-counts]').replaceChildren(...tiles.map(([k, label, sub]) => {
      const b = el('button', { type: 'button', class: 'health-count', 'data-k': k },
        k === 'all' || k === 'other' ? el('small', { text: label }) : pill(k), el('b', { text: String(val[k]) }), el('small', { text: sub }));
      b.addEventListener('click', () => setStatusFilter(k));
      return b;
    }));
    const gen = new Date(state.board.generated_at);
    $('[data-generated]').textContent = `Checked ${gen.toISOString().slice(0, 16).replace('T', ' ')} UTC · ${state.board.method.paths.toLocaleString('en-US')} simulated paths per window · windows ${state.board.method.windows.join(' / ')} trades`;
  }

  function visible(r) {
    const f = state.filter;
    const st = ['good', 'warning', 'critical'].includes(r.status) ? r.status : 'other';
    return (f.status === 'all' || f.status === st) && (f.asset === 'all' || assetOf(r.symbol) === f.asset) && (!f.b1s || r.in_best_1step);
  }

  function renderRows() {
    const rows = state.board.strategies.filter(visible);
    const body = $('[data-rows]');
    if (!rows.length) { body.replaceChildren(el('tr', {}, el('td', { colspan: 9, class: 'text-muted', text: 'No strategy matches these filters.' }))); return; }
    body.replaceChildren(...rows.map((r) => {
      const w = win100(r); const dd = worstDd(r);
      const tags = [r.research_only ? el('span', { class: 'badge badge-neutral ml-2', text: 'Research' }) : null, r.in_best_1step ? el('span', { class: 'badge badge-good ml-2', text: 'Best 1-Step' }) : null];
      const tr = el('tr', { tabindex: 0, 'data-slug': r.slug, class: state.open === r.slug ? 'is-open' : '' },
        el('td', {}, pill(r.status)),
        el('td', {}, el('div', { class: 'font-semibold', text: r.label }, ...tags), el('div', { class: 'text-[11px] text-muted', text: r.family || '' })),
        el('td', { class: 'font-mono text-xs', text: `${r.symbol} · ${r.timeframe}` }),
        el('td', { class: 'num', text: r.trades_per_month !== undefined ? fmt(r.trades_per_month, 1) : '—' }),
        el('td', { class: `num ${w && w.actual_r < 0 ? 'text-red-300' : ''}`, text: w ? signed(w.actual_r) : '—' }),
        el('td', {}, w ? meter(w.ret_pct, 'ret') : el('span', { class: 'text-muted', text: '—' })),
        el('td', {}, dd ? el('div', {}, meter(dd.dd_pct, 'dd'), el('div', { class: 'text-[10px] text-muted', text: `last ${dd.n} trades · ${fmt(dd.actual_dd_r, 1)}R` })) : el('span', { class: 'text-muted', text: '—' })),
        el('td', { class: 'num', text: r.current_dd_r !== undefined ? fmt(r.current_dd_r, 1) : '—' }),
        el('td', { class: 'text-xs', text: r.last_trade ? r.last_trade.slice(0, 10) : '—' }));
      const open = () => openDetail(r.slug);
      tr.addEventListener('click', open);
      tr.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
      return tr;
    }));
  }

  function setStatusFilter(v) {
    state.filter.status = v;
    $$('[data-filter-status] button').forEach((b) => b.classList.toggle('is-on', b.dataset.v === v));
    renderRows();
  }

  async function openDetail(slug) {
    const r = state.board.strategies.find((x) => x.slug === slug);
    state.open = slug; renderRows();
    const box = $('[data-detail]'); box.classList.remove('hidden');
    const title = $('[data-d-title]'); title.textContent = r.label;
    if (r.website) title.append(' ', el('a', { href: `/eas/${r.slug}?period=1y`, class: 'text-sm font-normal text-mint hover:underline', text: 'EA page →' }));
    $('[data-d-family]').textContent = `${r.symbol} · ${r.timeframe} · ${r.family || ''}`;
    $('[data-d-status]').replaceChildren(pill(r.status));
    $('[data-d-reasons]').replaceChildren(...(r.reasons || []).map((t) => el('li', { class: 'text-muted', text: `• ${t}` })));
    if (r.status === 'no-ledger') {
      $('[data-d-source]').textContent = ''; $('[data-d-windows]').replaceChildren(); $('[data-d-stats]').replaceChildren(); clearCanvas('[data-fan]'); clearCanvas('[data-equity]');
      box.scrollIntoView({ behavior: 'smooth', block: 'start' }); return;
    }
    const m = r.meta || {};
    $('[data-d-source]').textContent = `${m.source || ''}${m.sync_source ? ` · then ${m.sync_new_trades} newer trades from: ${m.sync_source}` : ''} · data to ${m.data_end || '—'}${m.note ? ` · ${m.note}` : ''}${r.note ? ` · ${r.note}` : ''}`;
    const d = await fetch(`/api/strategy-health/${encodeURIComponent(slug)}`).then((x) => (x.ok ? x.json() : null)).catch(() => null);
    if (!d || state.open !== slug) return;
    const head = el('tr', { class: 'font-mono text-[10px] uppercase tracking-[.1em] text-muted' }, ...['Trades', 'R', 'Return pct', 'DD R', 'DD pct', 'Expected R (5-95%)'].map((t) => el('th', { class: 'py-1 pr-3', text: t })));
    const rows = d.windows.map((w) => (w.skipped ? el('tr', {}, el('td', { class: 'py-1 pr-3', text: `Last ${w.n}` }), el('td', { colspan: 5, class: 'py-1 text-muted', text: 'not enough trades' }))
      : el('tr', { class: w.n === 10 ? 'text-muted' : '' },
        el('td', { class: 'py-1 pr-3', text: `Last ${w.n}${w.n === 10 ? ' (shown only)' : ''}` }), el('td', { class: 'py-1 pr-3', text: signed(w.actual_r) }),
        el('td', { class: `py-1 pr-3 ${w.ret_pct <= 10 ? 'text-amber-200' : ''} ${w.ret_pct <= 2.5 ? '!text-red-300' : ''}`, text: `${fmt(w.ret_pct, 1)}` }),
        el('td', { class: 'py-1 pr-3', text: fmt(w.actual_dd_r, 1) }),
        el('td', { class: `py-1 pr-3 ${w.dd_pct >= 90 ? 'text-amber-200' : ''} ${w.dd_pct >= 99 ? '!text-red-300' : ''}`, text: `${fmt(w.dd_pct, 1)}` }),
        el('td', { class: 'py-1 pr-3 text-muted', text: `${signed(w.expected_r)} (${signed(w.ret_band[0])} to ${signed(w.ret_band[1])})` }))));
    $('[data-d-windows]').replaceChildren(el('thead', {}, head), el('tbody', {}, ...rows));
    const tile = (k, v, t) => el('div', { title: t || '' }, el('span', { text: k }), el('strong', { text: v }));
    $('[data-d-stats]').replaceChildren(
      tile('Trades in ledger', `${d.trades.toLocaleString('en-US')}`), tile('Trades / month · / day', `${fmt(d.trades_per_month, 1)} · ${fmt(d.trades_per_day, 2)}`),
      tile('Avg R · history', signed(d.baseline_avg_r, 3)), tile('Avg R · last 100', signed(d.recent_avg_r, 3)),
      tile('Profit factor', fmt(d.profit_factor, 2)), tile('Win rate', `${fmt(d.win_rate_pct, 1)}%`),
      tile('Max closed DD', `${fmt(d.max_dd_r, 1)} R`, 'Closed-trade drawdown in R over the whole ledger; floating equity not included'), tile('Current DD', `${fmt(d.current_dd_r, 1)} R`),
      tile('Baseline trades', `${d.baseline_trades}${d.baseline_overlaps_recent ? ' (overlaps)' : ''}`, 'Trades the simulations were drawn from'),
      tile('Ledger', `${(d.first_trade || '').slice(0, 10)} → ${(d.last_trade || '').slice(0, 10)}`));
    state.detail = d; drawFan(d.fan); drawEquity(d.equity, Math.min(100, d.trades));
    box.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function canvasCtx(sel) {
    const c = $(sel); const ratio = window.devicePixelRatio || 1; const w = c.clientWidth || 600; const h = Number(c.getAttribute('height'));
    c.width = w * ratio; c.height = h * ratio; c.style.height = `${h}px`;
    const ctx = c.getContext('2d'); ctx.scale(ratio, ratio); ctx.clearRect(0, 0, w, h);
    return { c, ctx, w, h };
  }
  function clearCanvas(sel) { canvasCtx(sel); }

  function drawFan(fan) {
    const { c, ctx, w, h } = canvasCtx('[data-fan]');
    if (!fan) return;
    const B = fan.bands; const n = fan.actual.length;
    const all = [...B['1'], ...B['99'], ...fan.actual];
    const lo = Math.min(...all), hi = Math.max(...all);
    const pad = { l: 40, r: 12, t: 10, b: 22 };
    const x = (i) => pad.l + (i / (n - 1)) * (w - pad.l - pad.r);
    const y = (v) => pad.t + (1 - (v - lo) / ((hi - lo) || 1)) * (h - pad.t - pad.b);
    ctx.font = '10px "DM Mono", monospace'; ctx.lineWidth = 1;
    const ticks = 4;
    for (let k = 0; k <= ticks; k++) { const v = lo + (k / ticks) * (hi - lo); ctx.strokeStyle = 'rgba(255,255,255,.06)'; ctx.beginPath(); ctx.moveTo(pad.l, y(v)); ctx.lineTo(w - pad.r, y(v)); ctx.stroke(); ctx.fillStyle = '#789089'; ctx.fillText(`${v.toFixed(0)}R`, 4, y(v) + 3); }
    ctx.strokeStyle = 'rgba(255,255,255,.22)'; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(pad.l, y(0)); ctx.lineTo(w - pad.r, y(0)); ctx.stroke(); ctx.setLineDash([]);
    const band = (a, b, color) => { ctx.beginPath(); a.forEach((v, i) => (i ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v)))); for (let i = b.length - 1; i >= 0; i--) ctx.lineTo(x(i), y(b[i])); ctx.closePath(); ctx.fillStyle = color; ctx.fill(); };
    band(B['1'], B['99'], 'rgba(126,247,199,.07)'); band(B['5'], B['95'], 'rgba(126,247,199,.12)'); band(B['25'], B['75'], 'rgba(126,247,199,.2)');
    ctx.beginPath(); B['50'].forEach((v, i) => (i ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v)))); ctx.strokeStyle = 'rgba(126,247,199,.75)'; ctx.lineWidth = 1.5; ctx.setLineDash([5, 4]); ctx.stroke(); ctx.setLineDash([]);
    ctx.beginPath(); fan.actual.forEach((v, i) => (i ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v)))); ctx.strokeStyle = '#f5f7f6'; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = '#789089'; ctx.fillText('trade 0', pad.l, h - 6); ctx.fillText(`trade ${n - 1}`, w - pad.r - 52, h - 6);
    $('[data-fan-legend]').replaceChildren(
      el('span', {}, el('span', { class: 'health-legend-swatch', style: 'background:#f5f7f6' }), 'Actual last trades'),
      el('span', {}, el('span', { class: 'health-legend-swatch', style: 'background:rgba(126,247,199,.75)' }), 'Median path'),
      el('span', {}, el('span', { class: 'health-legend-swatch', style: 'background:rgba(126,247,199,.32)' }), '25-75%'),
      el('span', {}, el('span', { class: 'health-legend-swatch', style: 'background:rgba(126,247,199,.19)' }), '5-95%'),
      el('span', {}, el('span', { class: 'health-legend-swatch', style: 'background:rgba(126,247,199,.08)' }), '1-99%'));
    const tip = $('[data-fan-tip]');
    c.onmousemove = (e) => {
      const rect = c.getBoundingClientRect(); const i = Math.round(((e.clientX - rect.left - pad.l) / (w - pad.l - pad.r)) * (n - 1));
      if (i < 0 || i >= n) { tip.classList.add('hidden'); return; }
      tip.innerHTML = `<b>After trade ${i}</b><br>Actual ${signed(fan.actual[i])}R<br>Median ${signed(B['50'][i])}R<br>5-95%: ${signed(B['5'][i])} to ${signed(B['95'][i])}R<br>1-99%: ${signed(B['1'][i])} to ${signed(B['99'][i])}R`;
      tip.style.left = `${Math.min(w - 190, Math.max(0, x(i) + 10))}px`; tip.style.top = '10px'; tip.classList.remove('hidden');
    };
    c.onmouseleave = () => tip.classList.add('hidden');
  }

  function drawEquity(eq, recent) {
    const { ctx, w, h } = canvasCtx('[data-equity]');
    if (!eq || eq.length < 2) return;
    const lo = Math.min(...eq, 0), hi = Math.max(...eq, 0); const pad = { l: 40, r: 12, t: 8, b: 18 }; const n = eq.length;
    const x = (i) => pad.l + (i / (n - 1)) * (w - pad.l - pad.r); const y = (v) => pad.t + (1 - (v - lo) / ((hi - lo) || 1)) * (h - pad.t - pad.b);
    ctx.fillStyle = 'rgba(126,247,199,.06)'; ctx.fillRect(x(n - 1 - recent), pad.t, x(n - 1) - x(n - 1 - recent), h - pad.t - pad.b);
    ctx.font = '10px "DM Mono", monospace'; ctx.fillStyle = '#789089';
    [lo, hi].forEach((v) => ctx.fillText(`${v.toFixed(0)}R`, 4, y(v) + 3));
    ctx.beginPath(); eq.forEach((v, i) => (i ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v)))); ctx.strokeStyle = '#7ef7c7'; ctx.lineWidth = 1.6; ctx.stroke();
  }

  function renderCandidates() {
    const good = state.board.strategies.filter((r) => r.status === 'good');
    const holder = $('[data-candidates]');
    holder.replaceChildren(...good.map((r) => {
      const sim = state.propSlugs.has(r.slug);
      const box = el('input', { type: 'checkbox', value: r.slug, ...(sim ? {} : { disabled: 'disabled' }) });
      if (sim && r.in_best_1step) box.checked = true;
      return el('label', { class: `health-candidate ${sim ? '' : 'is-research'}`, title: sim ? 'Has simulator history' : 'Research only — no simulator history yet' }, box, r.label);
    }));
    const update = () => {
      const picks = $$('[data-candidates] input:checked').map((b) => b.value);
      const risk = Number($('[data-size-risk]').value) || 0.5;
      $('[data-size-go]').href = picks.length ? `/prop-simulator?healthy=${picks.join(',')}&risk=${risk}` : '/prop-simulator';
      $('[data-size-note]').textContent = `${picks.length} selected for sizing · ${good.length} in good health · ${good.filter((r) => !state.propSlugs.has(r.slug)).length} research-only (no simulator history yet).`;
    };
    root.addEventListener('change', (e) => { if (e.target.closest('[data-candidates]') || e.target.matches('[data-size-risk]')) update(); });
    update();
  }

  function wireFilters() {
    $$('[data-filter-status] button').forEach((b) => b.addEventListener('click', () => setStatusFilter(b.dataset.v)));
    $$('[data-filter-asset] button').forEach((b) => b.addEventListener('click', () => {
      state.filter.asset = b.dataset.v; $$('[data-filter-asset] button').forEach((x) => x.classList.toggle('is-on', x === b)); renderRows();
    }));
    $('[data-filter-b1s]').addEventListener('change', (e) => { state.filter.b1s = e.target.checked; renderRows(); });
  }

  async function init() {
    const board = await fetch('/api/strategy-health').then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (!board) { $('[data-rows]').replaceChildren(el('tr', {}, el('td', { colspan: 9, text: 'The health board has not been built yet.' }))); return; }
    state.board = board;
    const cat = await fetch('/api/prop-sim/catalog').then((r) => (r.ok ? r.json() : null)).catch(() => null);
    (cat?.eas || []).filter((e) => (e.supported_periods || []).length).forEach((e) => state.propSlugs.add(e.slug));
    renderCounts(); wireFilters(); renderRows(); renderCandidates();
    window.addEventListener('resize', () => { const d = state.detail; if (d && d.slug === state.open) { drawFan(d.fan); drawEquity(d.equity, Math.min(100, d.trades)); } });
  }
  init();
})();
