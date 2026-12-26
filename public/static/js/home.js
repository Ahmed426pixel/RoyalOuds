/* Home page: the collection and the index.
   The collection is pinned while you scroll through it; your scroll turns a ring of the seven flacons in 3D.
   The one in front is lit and its details show beneath; the others turn away into the dark.
   Let go between two flacons and the ring settles on the nearer one. */
(() => {
  const Z = window.RoyalOuds, D = document;
  if (!Z) return;
  const { clamp, reduce, fine } = Z;
  const sec = D.getElementById('collection');
  if (sec) {
    const stage = sec.querySelector('.coll-stage');
    const cards = [...sec.querySelectorAll('.card')];
    const infos = [...sec.querySelectorAll('.ci')];
    const no = D.getElementById('collNo'), bar = D.getElementById('collBar');
    const n = cards.length;
    let a = 0, ta = 0, cur = -1, lastY = scrollY, idle = 0, snapping = false, last = performance.now();
    const layout = () => {
      const w = cards[0].offsetWidth;
      return { gap: w * (innerWidth < 700 ? .78 : .74) };
    };
    let L = layout();
    addEventListener('resize', () => { L = layout(); });

    const range = () => { const r = sec.getBoundingClientRect(); return { r, total: Math.max(1, r.height - innerHeight) }; };
    const yFor = i => { const { r, total } = range(); return r.top + scrollY + total * (i / (n - 1)); };

    Z.tick(now => {
      const dt = Math.min(.1, (now - last) / 1000) || .016; last = now;
      const { r, total } = range();
      if (r.bottom < -40 || r.top > innerHeight + 40) return;
      const p = clamp(-r.top / total);
      ta = p * (n - 1);
      a += (ta - a) * (reduce ? 1 : 1 - Math.pow(1 - (Z.lenis ? .22 : .14), dt * 60));
      if (Math.abs(ta - a) < 1e-4) a = ta;
      const vel = ta - a;
      for (let i = 0; i < n; i++) {
        const c = cards[i], d = i - a, ad = Math.abs(d);
        const x = d * L.gap, ry = clamp(-d * 34, -64, 64) + clamp(vel * 30, -8, 8), z = -Math.min(ad, 3.5) * 190;
        const s = 1 - Math.min(ad, 3) * .05;
        c._s = s;
        c.style.transform = reduce
          ? `translate3d(${x.toFixed(1)}px,0,0) scale(${s.toFixed(3)})`
          : `translate3d(${x.toFixed(1)}px,0,${z.toFixed(1)}px) rotateY(${ry.toFixed(2)}deg) scale(${s.toFixed(3)})`;
        c.style.opacity = clamp(1.25 - Math.max(0, ad - 2.2) * .7).toFixed(3);
        c.style.setProperty('--lit', clamp(1 - ad * 1.4).toFixed(3));
        c.style.zIndex = 100 - Math.round(ad * 10);
      }
      const i = Math.round(clamp(a, 0, n - 1));
      if (i !== cur) {
        cur = i;
        infos.forEach((el, k) => el.classList.toggle('on', k === i));
        cards.forEach((el, k) => { el.classList.toggle('front', k === i); el.querySelector('a').tabIndex = 0; });
        infos.forEach((el, k) => { const b = el.querySelector('.btn'); if (b) b.tabIndex = k === i ? 0 : -1; });
        stage.style.setProperty('--oil', getComputedStyle(cards[i]).getPropertyValue('--oil'));
        if (no) no.textContent = String(i + 1).padStart(2, '0');
      }
      if (bar) bar.style.transform = `scaleX(${p.toFixed(3)})`;
      // settle on the nearer flacon once the scroll stops between two
      if (Math.abs(scrollY - lastY) > .5) { idle = now; lastY = scrollY; }
      if (!snapping && now - idle > 220 && p > 0 && p < 1 && Math.abs(ta - Math.round(ta)) > .02 && Math.abs(vel) < .01 && r.top < 0) {
        snapping = true;
        Z.scrollTo(yFor(Math.round(ta)), { duration: .9 });
        setTimeout(() => { snapping = false; idle = performance.now(); }, 950);
      }
    });

    // keyboard: tabbing to a flacon brings it to the front
    cards.forEach((c, i) => c.querySelector('a').addEventListener('focus', () => {
      if (Math.round(a) !== i) Z.scrollTo(yFor(i), { duration: .9 });
    }));
    // on touch screens the first tap on a flacon that is not in front brings it to the front
    cards.forEach((c, i) => c.querySelector('a').addEventListener('click', e => {
      if (Math.round(a) !== i) { e.preventDefault(); Z.scrollTo(yFor(i), { duration: .9 }); }
    }));
  }

  /* the index: the flacon floats beside your cursor, tilting with its movement */
  const peek = D.getElementById('peek');
  if (peek && fine && !reduce) {
    const imgs = [...peek.querySelectorAll('img')];
    let x = 0, y = 0, tx = 0, ty = 0, on = false, shown = -1;
    D.querySelectorAll('.idx a').forEach(a => {
      a.addEventListener('pointerenter', () => {
        const k = +a.dataset.peek; on = true;
        if (k !== shown) { imgs.forEach((im, j) => im.classList.toggle('on', j === k)); shown = k; }
        peek.classList.add('on');
      });
      a.addEventListener('pointerleave', () => { on = false; peek.classList.remove('on'); });
    });
    addEventListener('pointermove', e => { tx = e.clientX; ty = e.clientY; }, { passive: true });
    Z.tick(() => {
      if (!on && !peek.classList.contains('on')) return;
      const vx = tx - x; x += vx * .14; y += (ty - y) * .14;
      peek.style.transform = `translate3d(${(x + 36).toFixed(1)}px,${(y - 150).toFixed(1)}px,0) perspective(700px) rotateY(${clamp(vx * .12, -18, 18).toFixed(2)}deg) rotateZ(${clamp(vx * .03, -5, 5).toFixed(2)}deg)`;
    });
  }
})();
