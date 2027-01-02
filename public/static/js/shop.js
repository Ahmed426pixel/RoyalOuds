/* The shop: the bag drawer, the order boxes (size, quantity, add to bag, buy now) and the checkout form.
   The bag lives on the server (in the visitor's cookie); this script only shows it and sends changes. */
(() => {
  const D = document, R = D.documentElement;
  const $ = (s, r = D) => r.querySelector(s), $$ = (s, r = D) => [...r.querySelectorAll(s)];
  const bag = $('#bag');
  const Z = () => window.RoyalOuds;
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  async function api(url, body) {
    const r = await fetch(url, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), credentials: 'same-origin' } : { credentials: 'same-origin' });
    const j = await r.json().catch(() => ({ ok: false, error: 'Something went wrong. Please try again.' }));
    j.status = r.status;
    return j;
  }

  /* ---------------- the bag drawer ---------------- */
  let open = false, lastFocus = null;
  function setCount(n) {
    $$('[data-bag-count]').forEach(el => { el.textContent = n; el.hidden = !n; });
  }
  function render(c) {
    if (!bag || !c) return;
    setCount(c.count || 0);
    const list = $('[data-bag-lines]', bag), rm = bag.dataset.remove || 'Remove';
    list.innerHTML = (c.lines || []).map(x => `
      <li class="bag-line" style="--oil:${esc(x.oil)}" data-v="${x.variant_id}">
        <a class="bag-img" href="${esc(x.url)}"><img src="${esc(x.img)}" alt="" width="96" height="128"></a>
        <div class="bag-info">
          <a class="bag-name" href="${esc(x.url)}">${esc(x.name)}</a>
          <span class="lbl">${esc(x.size)} <i class="sep"></i> ${esc(x.price_str)}</span>
          <div class="bag-row">
            <div class="qty qty-sm"><button type="button" data-dq="-1" aria-label="One less">&minus;</button><span>${x.qty}</span><button type="button" data-dq="1" aria-label="One more"${x.stock !== null && x.qty >= x.stock ? ' disabled' : ''}>+</button></div>
            <button class="bag-rm lbl" type="button" data-rm>${esc(rm)}</button>
          </div>
        </div>
        <b class="bag-amt">${esc(x.line_str)}</b>
      </li>`).join('');
    const empty = !(c.lines || []).length;
    $('[data-bag-empty]', bag).hidden = !empty;
    $('[data-bag-foot]', bag).hidden = empty;
    $('[data-bag-subtotal]', bag).textContent = c.subtotal_str || '';
    $('[data-bag-delivery]', bag).textContent = c.delivery_str || '';
    $('[data-bag-total]', bag).textContent = c.total_str || '';
    $('[data-bag-free]', bag).textContent = c.free_note || '';
    notice(c.notice || '');
  }
  function notice(msg) { const n = bag && $('[data-bag-notice]', bag); if (n) { n.textContent = msg; n.hidden = !msg; } }
  function show(on) {
    if (!bag || on === open) return;
    open = on;
    bag.setAttribute('aria-hidden', String(!on));
    R.classList.toggle('bag-open', on);
    const z = Z(); if (z && z.lock) z.lock(on);
    if (on) { lastFocus = D.activeElement; setTimeout(() => $('.bag-panel', bag).focus(), 60); }
    else if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  async function refresh() { render(await api('/api/cart')); }
  async function change(variant_id, qty, mode) {
    const c = await api('/api/cart', { variant_id, qty, mode });
    if (c.ok) render(c); else notice(c.error || '');
    return c;
  }

  if (bag) {
    $$('[data-bag-open]').forEach(a => a.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault(); e.stopPropagation();
      if (Z() && Z().setMenu) Z().setMenu(false);
      show(true); refresh();
    }));
    bag.addEventListener('click', e => {
      if (e.target.closest('[data-bag-close]')) { show(false); return; }
      const li = e.target.closest('.bag-line'); if (!li) return;
      const v = +li.dataset.v, q = +li.querySelector('.qty span').textContent;
      if (e.target.closest('[data-rm]')) change(v, 0, 'set');
      const d = e.target.closest('[data-dq]'); if (d) change(v, q + +d.dataset.dq, 'set');
    });
    addEventListener('keydown', e => {
      if (!open) return;
      if (e.key === 'Escape') show(false);
      if (e.key === 'Tab') {                                      // keep the keyboard inside the drawer
        const f = $$('a[href], button:not([disabled]), [tabindex="0"]', $('.bag-panel', bag)).filter(x => x.offsetParent);
        if (!f.length) return;
        if (e.shiftKey && D.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && D.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
      }
    });
    addEventListener('pageshow', e => { if (e.persisted) { show(false); refresh(); } });
  }

  /* ---------------- order boxes ---------------- */
  $$('[data-buy]').forEach(form => {
    const price = $('[data-buy-price] .now', form), was = $('[data-buy-price] .was', form), usd = $('[data-buy-price] .usd', form);
    const low = $('[data-buy-low]', form), status = $('[data-buy-status]', form), qty = $('input[name=qty]', form);
    const chosen = () => $('input[name=variant]:checked', form) || $('input[type=hidden][name=variant]', form);
    function sync() {
      const v = chosen(); if (!v) return;
      price.textContent = v.dataset.price;
      if (usd) { usd.textContent = v.dataset.usd || ''; usd.hidden = !v.dataset.usd; }
      if (was) { was.textContent = v.dataset.was || ''; was.hidden = !v.dataset.was; }
      const st = v.dataset.stock === '' ? null : +v.dataset.stock;
      if (low) { low.hidden = !(st !== null && st > 0 && st <= 3); low.textContent = (low.dataset.tpl || '').replace('{n}', st); }
      if (qty) { qty.max = st !== null ? Math.max(1, Math.min(20, st)) : 20; if (+qty.value > +qty.max) qty.value = qty.max; }
    }
    form.addEventListener('change', e => { if (e.target.name === 'variant') sync(); });
    $$('[data-q]', form).forEach(b => b.addEventListener('click', () => {
      qty.value = Math.max(1, Math.min(+qty.max || 20, (+qty.value || 1) + +b.dataset.q));
    }));
    sync();
    async function add(goNow) {
      const v = chosen(); if (!v) return;
      const btns = $$('button', form); btns.forEach(b => b.disabled = true);
      status.textContent = ''; status.classList.remove('bad');
      const c = await change(+v.value, qty ? Math.max(1, +qty.value || 1) : 1, 'add');
      btns.forEach(b => b.disabled = false);
      if (!c.ok) { status.textContent = c.error || 'Please try again.'; status.classList.add('bad'); return; }
      if (goNow) { location.href = '/checkout'; return; }
      status.textContent = c.notice || status.dataset.added || '';
      if (bag) show(true);
    }
    form.addEventListener('submit', e => { e.preventDefault(); add(false); });
    const now = $('[data-now]', form); if (now) now.addEventListener('click', () => add(true));
  });

  /* ---------------- checkout ---------------- */
  const co = $('#checkout');
  if (co) {
    const btn = $('button[type=submit]', co), lab = $('span', btn), st = $('.co-status', co);
    const label = () => { lab.textContent = co.dataset.place; };
    co.addEventListener('change', e => { if (e.target.name === 'method') label(); });
    label();
    let busy = false;
    co.addEventListener('submit', async e => {
      e.preventDefault();
      if (busy) return;
      $$('.err', co).forEach(x => x.textContent = '');
      st.textContent = ''; st.classList.remove('bad');
      const body = Object.fromEntries(new FormData(co));
      busy = true; btn.disabled = true; lab.textContent = co.dataset.placing;
      let j;
      try { j = await api('/api/checkout', body); } catch (x) { j = { ok: false, error: 'We could not reach the shop. Check your connection and try again.' }; }
      if (j.ok && j.redirect) { location.href = j.redirect; return; }
      busy = false; btn.disabled = false; label();
      if (j.errors) {
        Object.entries(j.errors).forEach(([k, v]) => { const el = $(`.err[data-for=${k}]`, co); if (el) el.textContent = v; });
        const bad = $(`[name=${Object.keys(j.errors)[0]}]`, co); if (bad) { bad.focus(); bad.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
      } else {
        st.textContent = j.error || 'Something went wrong. Please try again.'; st.classList.add('bad');
        if (j.status === 409) setTimeout(() => location.reload(), 2500);
      }
    });
  }

  /* bank details: tap to copy */
  $$('[data-copy]').forEach(el => {
    el.setAttribute('role', 'button'); el.tabIndex = 0; el.title = 'Copy';
    const go = () => { navigator.clipboard && navigator.clipboard.writeText(el.textContent.trim()).then(() => { el.classList.add('copied'); setTimeout(() => el.classList.remove('copied'), 1400); }); };
    el.addEventListener('click', go); el.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  });

  /* pages without a film are ready at once (fx.js handles that); make sure the bag count is right after back/forward */
  if (bag && performance.getEntriesByType && (performance.getEntriesByType('navigation')[0] || {}).type === 'back_forward') refresh();
})();
