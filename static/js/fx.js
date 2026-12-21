/* Shared layer for every page: one animation loop, smooth wheel scrolling on laptops, the nav, the menu,
   page transitions, and the scroll-linked 3D that every section uses:
     [data-depth]  rises out of the page, tilted back in 3D, as it scrolls into view (and settles flat)
     [data-split]  a paragraph whose words turn up toward you one after another as you scroll
   Everything animates transform and opacity only. */
(() => {
  const D = document, R = D.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const lite = R.classList.contains('lite');
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const $ = (s, r = D) => r.querySelector(s), $$ = (s, r = D) => [...r.querySelectorAll(s)];
  const Z = window.RoyalOuds = { reduce, fine, lite, clamp, lenis: null, vh: innerHeight, vw: innerWidth };

  /* one requestAnimationFrame loop for the whole site */
  const jobs = [];
  Z.tick = fn => { jobs.push(fn); };
  (function loop(t) { for (let i = 0; i < jobs.length; i++) jobs[i](t); requestAnimationFrame(loop); })(performance.now());

  /* smooth wheel scrolling on laptops; phones keep their own native scrolling, which is already the smoothest */
  if (window.Lenis && fine && !reduce) {
    const lenis = Z.lenis = new Lenis({ lerp: .085, wheelMultiplier: .85, smoothTouch: false, syncTouch: false });
    Z.tick(t => lenis.raf(t));
  }
  Z.scrollTo = (y, o = {}) => Z.lenis
    ? Z.lenis.scrollTo(y, { duration: o.duration ?? 1.8, easing: t => 1 - Math.pow(1 - t, 4), immediate: !!o.immediate, force: true })
    : scrollTo({ top: y, behavior: reduce || o.immediate ? 'auto' : 'smooth' });
  Z.lock = on => { R.classList.toggle('lock', on); if (Z.lenis) on ? Z.lenis.stop() : Z.lenis.start(); };

  let vh = innerHeight;
  addEventListener('resize', () => { vh = Z.vh = innerHeight; Z.vw = innerWidth; });

  /* [data-depth]: progress k goes 0 -> 1 while the element's top travels from the bottom of the screen to 78% up */
  const depth = [];
  function addDepth(el) { depth.push({ el, k: -1 }); }
  const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(e => {
    const d = depth.find(x => x.el === e.target); if (d) d.vis = e.isIntersecting;
  }), { rootMargin: '10% 0px 10% 0px' }) : null;
  Z.tick(() => {
    for (const d of depth) {
      if (d.done || (io && !d.vis)) continue;
      const r = d.el.getBoundingClientRect();
      const k = reduce ? 1 : clamp((vh - r.top) / (vh * .42));
      if (Math.abs(k - d.k) < .001) continue;
      d.k = k;
      const e = 1 - Math.pow(1 - k, 3), i = 1 - e;
      d.el.style.opacity = clamp(k * 1.6).toFixed(3);
      d.el.style.transform = k >= 1 ? 'none' : `perspective(1100px) translate3d(0,${(i * 70).toFixed(1)}px,${(-i * 160).toFixed(1)}px) rotateX(${(i * 24).toFixed(2)}deg)`;
    }
  });

  /* [data-split]: words flip up toward you, one after another, as the paragraph scrolls through */
  const splits = [];
  function addSplit(el) {
    const words = el.textContent.trim().split(/\s+/);
    el.textContent = '';
    el.setAttribute('aria-label', words.join(' '));
    const spans = words.map((w, i) => {
      const s = D.createElement('span'); s.className = 'w'; s.setAttribute('aria-hidden', 'true');
      s.textContent = w; el.appendChild(s); if (i < words.length - 1) el.appendChild(D.createTextNode(' '));
      return s;
    });
    splits.push({ el, spans, last: -1 });
  }
  Z.tick(() => {
    for (const s of splits) {
      const r = s.el.getBoundingClientRect();
      if (r.bottom < -50 || r.top > vh + 50) continue;
      const k = reduce ? 1 : clamp((vh * .92 - r.top) / (r.height + vh * .38));
      const q = Math.round(k * 400);
      if (q === s.last) continue; s.last = q;
      const n = s.spans.length;
      s.spans.forEach((w, i) => {
        const t = clamp(k * (n + 6) / 6 - i / 6), e = t * t * (3 - 2 * t);
        w.style.opacity = (.12 + .88 * e).toFixed(3);
        w.style.transform = e >= 1 ? 'none' : `perspective(600px) translate3d(0,${((1 - e) * .35).toFixed(3)}em,0) rotateX(${((1 - e) * -70).toFixed(1)}deg)`;
      });
    }
  });

  /* nav: hides while you read down, returns when you scroll up */
  const nav = $('#nav');
  let lastY = scrollY, menuOpen = false;
  Z.tick(() => {
    const y = scrollY, dy = y - lastY;
    if (Math.abs(dy) > 4 && !menuOpen) nav.classList.toggle('hide', dy > 0 && y > 160);
    nav.classList.toggle('solid', (y > 40 && !R.classList.contains('on-film')) || menuOpen);
    lastY = y;
  });

  /* menu */
  const mBtn = $('#menuBtn'), menu = $('#menu');
  function setMenu(open) {
    if (open === menuOpen) return;
    menuOpen = open;
    R.classList.toggle('menu-open', open); Z.lock(open);
    mBtn.setAttribute('aria-expanded', open); menu.setAttribute('aria-hidden', !open);
    mBtn.querySelector('span').textContent = open ? 'Close' : 'Menu';
    nav.classList.remove('hide');
  }
  Z.setMenu = setMenu;
  if (mBtn) mBtn.addEventListener('click', () => setMenu(!menuOpen));
  addEventListener('keydown', e => { if (e.key === 'Escape') setMenu(false); });

  /* links: anchors on the same page glide, other pages leave through a veil */
  D.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (a.target && a.target !== '_self') return;
    let u; try { u = new URL(a.href, location.href); } catch (x) { return; }
    if (!/^https?:$/.test(u.protocol) || u.origin !== location.origin) return;
    if (u.pathname === location.pathname) {
      if (!u.hash || u.hash === '#') return;
      const el = D.getElementById(decodeURIComponent(u.hash.slice(1))); if (!el) return;
      e.preventDefault();
      const go = () => Z.scrollTo(el.getBoundingClientRect().top + scrollY + (el.dataset.at ? +el.dataset.at * vh : 0), { duration: 1.8 });
      if (menuOpen) { setMenu(false); setTimeout(go, 300); } else go();
      history.replaceState(null, '', u.hash);
      return;
    }
    if (reduce) return;
    e.preventDefault();
    const go = () => { try { sessionStorage.setItem('zveil', '1'); } catch (x) {} location.href = u.href; };
    R.classList.add('leaving');
    setTimeout(go, 560);
  });
  addEventListener('pageshow', e => { if (e.persisted) R.classList.remove('leaving', 'veiled', 'lifting'); });

  /* ready: the film's loader calls Z.ready when its first pictures are in; pages without a film are ready at once */
  Z.ready = () => {
    if (R.classList.contains('ready')) return;
    R.classList.add('ready');
    if (R.classList.contains('veiled')) {
      requestAnimationFrame(() => requestAnimationFrame(() => R.classList.add('lifting')));
      setTimeout(() => R.classList.remove('veiled', 'lifting'), 1000);
    }
    D.dispatchEvent(new Event('royalouds:ready'));
    if (location.hash) {
      const el = D.getElementById(location.hash.slice(1));
      if (el) setTimeout(() => Z.scrollTo(el.getBoundingClientRect().top + scrollY, { immediate: true }), 40);
    }
  };
  const start = () => {
    $$('[data-depth]').forEach(el => { addDepth(el); io && io.observe(el); });
    $$('[data-split]').forEach(addSplit);
    if (!$('[data-film]')) Z.ready();
  };
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();
})();
