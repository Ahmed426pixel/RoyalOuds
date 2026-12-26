/* Small helpers for the admin panel. They live in this file (not in the pages) so the site's security policy
   can refuse any script that is written into a page. */
(function () {
  'use strict';
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  // the phone menu
  $$('[data-toggle]').forEach(b => b.addEventListener('click', () => {
    const el = document.getElementById(b.dataset.toggle);
    if (el) el.classList.toggle('open');
  }));

  // lists that filter as soon as a choice is made
  $$('select[data-autosubmit]').forEach(s => s.addEventListener('change', () => s.form && s.form.submit()));

  // whole table rows that open an order
  $$('tr[data-href]').forEach(tr => {
    tr.addEventListener('click', e => { if (!e.target.closest('a, button, input, select, label')) location.href = tr.dataset.href; });
  });

  // ask before deleting
  $$('form[data-confirm]').forEach(f => f.addEventListener('submit', e => {
    if (!confirm(f.dataset.confirm)) e.preventDefault();
  }));

  // the print button on the packing slip
  $$('[data-print]').forEach(b => b.addEventListener('click', () => window.print()));

  // products: add another size row without saving first
  const add = document.querySelector('[data-add-size]');
  if (add) add.addEventListener('click', () => {
    const table = document.querySelector('.vtable');
    const count = document.querySelector('input[name="vcount"]');
    const rows = table.querySelectorAll('tr');
    const last = rows[rows.length - 1];
    const n = parseInt(count.value, 10) || 0;
    const row = last.cloneNode(true);
    row.querySelectorAll('input, select').forEach(el => {
      el.name = el.name.replace(/^v\d+-/, 'v' + n + '-');
      if (el.type === 'checkbox') el.checked = el.name.endsWith('-active');
      else if (el.tagName === 'SELECT') el.selectedIndex = Math.max(0, Array.from(el.options).findIndex(o => o.value === 'ml'));
      else el.value = '';
    });
    const del = row.querySelector('input[name$="-delete"]');
    if (del) del.closest('td').textContent = '';
    last.after(row);
    count.value = n + 1;
    row.querySelector('input:not([type=hidden])').focus();
  });

  // products: show how the title and description will look on Google
  const st = document.querySelector('[name="seo_title"]'), sd = document.querySelector('[name="seo_description"]');
  const pt = document.querySelector('[data-serp-title]'), pd = document.querySelector('[data-serp-desc]');
  if (st && sd && pt && pd) {
    const upd = () => {
      pt.textContent = st.value || st.placeholder;
      pd.textContent = sd.value || sd.placeholder;
      const n1 = document.querySelector('[data-count="seo_title"]'), n2 = document.querySelector('[data-count="seo_description"]');
      if (n1) n1.textContent = (st.value || st.placeholder).length + ' / 60';
      if (n2) n2.textContent = (sd.value || sd.placeholder).length + ' / 160';
    };
    st.addEventListener('input', upd); sd.addEventListener('input', upd); upd();
  }

  // pictures: big phone photos are made smaller in the browser before upload. Online (Vercel) one upload may be
  // at most about 4 MB, and the site never uses more than 1600 pixels anyway.
  document.querySelectorAll('input[type=file][accept*="image"]').forEach(inp => {
    inp.addEventListener('change', async () => {
      const f = inp.files && inp.files[0];
      if (!f || f.size < 1200 * 1024 || !window.DataTransfer || !window.createImageBitmap) return;
      try {
        const bmp = await createImageBitmap(f, { imageOrientation: 'from-image' });
        const png = inp.name === 'courier_logo', max = png ? 1200 : 2000;
        const k = Math.min(1, max / Math.max(bmp.width, bmp.height));
        const c = document.createElement('canvas');
        c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
        c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
        const type = png ? 'image/png' : 'image/jpeg';
        const blob = await new Promise(r => c.toBlob(r, type, 0.88));
        if (!blob || blob.size >= f.size) return;
        const dt = new DataTransfer();
        dt.items.add(new File([blob], f.name.replace(/\.[^.]+$/, '') + (png ? '.png' : '.jpg'), { type }));
        inp.files = dt.files;
      } catch (e) { /* keep the original file */ }
    });
  });
})();
