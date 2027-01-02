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

/* Reviews on a product page: stars, words and up to three photos. The photos are made small here, before they are sent,
   so a phone on a slow connection can send them too. A new review waits for the shop's approval. */
(() => {
  const D = document, form = D.getElementById('reviewForm'), list = D.getElementById('reviewList');
  if (!form || !list) return;
  const more = D.getElementById('reviewMore');
  if (more) more.addEventListener('click', () => { list.querySelectorAll('.rest').forEach(x => { x.hidden = false; }); more.remove(); });
  const err = (k, v) => { const el = form.querySelector(`.err[data-for=${k}]`); if (el) el.textContent = v; };
  const pick = D.getElementById('revPhotos'), thumbs = D.getElementById('revThumbs'), MAX = 3;
  let photos = [];
  const small = file => new Promise((ok, no) => {
    const u = URL.createObjectURL(file), im = new Image();
    im.onload = () => {
      const k = Math.min(1, 1400 / Math.max(im.naturalWidth, im.naturalHeight)), c = D.createElement('canvas');
      c.width = Math.max(1, Math.round(im.naturalWidth * k)); c.height = Math.max(1, Math.round(im.naturalHeight * k));
      c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); URL.revokeObjectURL(u);
      ok(c.toDataURL('image/jpeg', .82));
    };
    im.onerror = () => { URL.revokeObjectURL(u); no(new Error('not a picture')); };
    im.src = u;
  });
  function draw() {
    thumbs.replaceChildren(...photos.map((src, i) => {
      const li = D.createElement('li'), im = D.createElement('img'), b = D.createElement('button');
      im.src = src; im.alt = `Your photo ${i + 1}`;
      b.type = 'button'; b.textContent = '\u00d7'; b.setAttribute('aria-label', `Remove photo ${i + 1}`);
      b.addEventListener('click', () => { photos.splice(i, 1); draw(); });
      li.append(im, b); return li;
    }));
  }
  pick.addEventListener('change', async () => {
    err('photos', '');
    const files = [...pick.files]; pick.value = '';
    for (const f of files) {
      if (photos.length >= MAX) { err('photos', `You can add up to ${MAX} photos.`); break; }
      try { photos.push(await small(f)); } catch (x) { err('photos', 'That photo could not be opened. Please use JPG, PNG or WebP.'); }
      draw();
    }
  });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const st = form.querySelector('.enq-status'), btn = form.querySelector('button[type=submit]'), lab = btn.querySelector('span'), idle = lab.textContent;
    form.querySelectorAll('.err').forEach(x => { x.textContent = ''; });
    st.className = 'enq-status'; st.textContent = '';
    btn.disabled = true; lab.textContent = form.dataset.sending;
    try {
      const d = new FormData(form);
      const r = await fetch('/api/review', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product: form.dataset.product, name: d.get('name'), review: d.get('review'), rating: d.get('rating'), photos, website: d.get('website') }) });
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.ok) {
        form.reset(); photos = []; draw();
        st.className = 'enq-status ok'; st.textContent = form.dataset.thanks;
      } else if (j.errors) {
        Object.entries(j.errors).forEach(([k, v]) => err(k, v));
        const bad = form.querySelector(`[name=${Object.keys(j.errors)[0]}]`); if (bad) bad.focus();
      } else st.textContent = j.error || form.dataset.error;
    } catch { st.textContent = form.dataset.error; }
    btn.disabled = false; lab.textContent = idle;
  });
})();
