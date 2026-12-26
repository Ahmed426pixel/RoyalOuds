/* Enquiry form. */
(() => {
  const form = document.getElementById('enquiry');
  if (!form) return;
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const st = form.querySelector('.enq-status'), btn = form.querySelector('button[type=submit]'), lab = btn.querySelector('span');
    form.querySelectorAll('.err').forEach(x => x.textContent = '');
    st.className = 'enq-status'; st.textContent = '';
    const idle = lab.textContent;
    btn.disabled = true; lab.textContent = form.dataset.sending || 'Sending';
    try {
      const body = Object.fromEntries(new FormData(form));
      const r = await fetch('/api/enquiry', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.ok) {
        form.classList.add('sent');
        st.className = 'enq-status ok';
        st.textContent = (form.dataset.thanks || 'Thank you, {first}.').replace(/\{first\}/g, body.name.split(' ')[0]);
      } else if (j.errors) {
        Object.entries(j.errors).forEach(([k, v]) => { const el = form.querySelector(`.err[data-for=${k}]`); if (el) el.textContent = v; });
        const bad = form.querySelector(`[name=${Object.keys(j.errors)[0]}]`); bad && bad.focus();
      } else {
        st.textContent = j.error || 'Something went wrong on our side. Please message us on WhatsApp instead.';
      }
    } catch {
      st.textContent = 'We could not reach the server. Check your connection or message us on WhatsApp.';
    }
    btn.disabled = false; lab.textContent = idle;
  });
})();

/* Reviews on a product page: posting one shows it at the top of the list straight away. */
(() => {
  const D = document, form = D.getElementById('reviewForm'), list = D.getElementById('reviewList');
  if (!form || !list) return;
  const more = D.getElementById('reviewMore');
  if (more) more.addEventListener('click', () => { list.querySelectorAll('.rest').forEach(x => { x.hidden = false; }); more.remove(); });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const st = form.querySelector('.enq-status'), btn = form.querySelector('button[type=submit]'), lab = btn.querySelector('span'), idle = lab.textContent;
    form.querySelectorAll('.err').forEach(x => { x.textContent = ''; });
    st.className = 'enq-status'; st.textContent = '';
    btn.disabled = true; lab.textContent = form.dataset.sending;
    try {
      const d = new FormData(form);
      const r = await fetch('/api/review', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product: form.dataset.product, name: d.get('name'), review: d.get('review'), website: d.get('website') }) });
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.ok) {
        const li = D.createElement('li'), p = D.createElement('p'), by = D.createElement('p'), b = D.createElement('b'), t = D.createElement('time');
        p.className = 'rev-body'; p.textContent = j.review.body; by.className = 'rev-by'; b.textContent = j.review.name; t.textContent = j.review.day;
        by.append(b, t); li.append(p, by); li.className = 'fresh'; list.prepend(li);
        D.querySelector('.rev-empty').hidden = true;
        form.reset();
        st.className = 'enq-status ok'; st.textContent = form.dataset.thanks;
      } else if (j.errors) {
        Object.entries(j.errors).forEach(([k, v]) => { const el = form.querySelector(`.err[data-for=${k}]`); if (el) el.textContent = v; });
        const bad = form.querySelector(`[name=${Object.keys(j.errors)[0]}]`); if (bad) bad.focus();
      } else st.textContent = j.error || form.dataset.error;
    } catch { st.textContent = form.dataset.error; }
    btn.disabled = false; lab.textContent = idle;
  });
})();
