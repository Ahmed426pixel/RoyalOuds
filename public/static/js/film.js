/* The scroll films. A film is cut into 240 pictures; the page's scroll position picks the picture, so the film
   plays forward as you scroll down and backward as you scroll up. The picture is drawn on a canvas that sits on
   a plane floating in 3D: it swings in from the dark when the page opens, leans with the speed of your scroll,
   sways a little and follows the mouse. Between pictures it cross-fades, so even a slow scroll stays smooth.

   <section data-film data-mode="house|pdp" data-base="/static/frames/x" data-n="240" data-pn="120"
            data-ar="1.777" data-end=".9">  with .stage > .space > .plane > canvas, and .cap[data-a][data-b]
   house: at the end the film sinks back into the dark.  pdp: at the end the last picture (the filled flacon)
   moves aside (or dims, on phones) and the details (.land) come up beside it.

   Phones and upright screens get upright pictures (p-001.jpg ... p-120.jpg, every second frame of the film);
   wide screens get d-001.jpg ... d-240.jpg. Computers without a graphics chip get the same motion in 2D.

   Phones and tablets do not scroll through the film at all: there it plays by itself, as a video (see Movie below).
   base.html puts the class "vid" on the page for them. */
(() => {
  const Z = window.RoyalOuds, D = document, R = D.documentElement;
  if (!Z) return;
  const { clamp, reduce, lite, fine } = Z;
  const smooth = t => t * t * (3 - 2 * t);
  const mix = (a, b, t) => a + (b - a) * t;

  const flat = reduce || (() => {               // tilted layers are slow to draw without a graphics chip
    try {
      const g = D.createElement('canvas').getContext('webgl');
      if (!g) return true;
      const x = g.getExtension('WEBGL_debug_renderer_info');
      const r = x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : '';
      const l = g.getExtension('WEBGL_lose_context'); l && l.loseContext();
      return /swiftshader|llvmpipe|softpipe|software|basic render/i.test(r);
    } catch (e) { return true; }
  })();
  if (flat) R.classList.add('flat');
  const BLOBS = !!(window.createImageBitmap && window.fetch && window.Blob);

  let mx = 0, my = 0, tmx = 0, tmy = 0;
  if (fine && !reduce) addEventListener('pointermove', e => { tmx = e.clientX / innerWidth * 2 - 1; tmy = e.clientY / innerHeight * 2 - 1; }, { passive: true });

  class Film {
    constructor(sec) {
      this.sec = sec;
      this.stage = sec.querySelector('.stage');
      this.plane = sec.querySelector('.plane');
      this.cv = sec.querySelector('canvas');
      this.ctx = this.cv.getContext('2d', { alpha: false });
      this.glare = sec.querySelector('.glare');
      this.shade = sec.querySelector('.shade');
      this.land = sec.querySelector('.land');
      this.count = sec.querySelector('.fcount b');
      this.bar = sec.querySelector('.fcount s, .rail-bar');
      this.caps = [...sec.querySelectorAll('.cap')].map(el => ({ el, a: +el.dataset.a, b: +el.dataset.b, on: false }));
      this.rail = [...sec.querySelectorAll('.rail li')].map(el => ({ el, a: +el.dataset.a, b: +el.dataset.b, on: false }));
      this.mode = sec.dataset.mode;
      this.END = +sec.dataset.end || .9;
      this.N = +sec.dataset.n; this.PN = +sec.dataset.pn; this.AR = +sec.dataset.ar;
      this.base = sec.dataset.base;
      this.tp = 0; this.sp = 0; this.iv = reduce ? 1 : 0; this.t0 = 0; this.lastF = -1; this.dirty = true; this.ui = '';
      this.sets = {};
      this.pick(); this.layout();
      addEventListener('resize', () => { this.pick(); this.layout(); });
    }

    /* upright pictures on upright screens, wide pictures on wide ones */
    pick() {
      const up = innerWidth / innerHeight < .85;
      const key = up ? 'p' : 'd';
      if (this.key === key) return;
      this.key = key; this.up = up;
      if (!this.sets[key]) {
        const total = up ? this.PN : this.N, step = (!up && lite) ? 2 : 1, list = [];
        for (let f = 1; f <= total; f += step) list.push(f);
        if (list[list.length - 1] !== total) list.push(total);
        this.sets[key] = { key, list, imgs: new Array(list.length), bmp: new Map(), pend: new Set(), ar: up ? 9 / 16 : this.AR, started: false };
      }
      this.set = this.sets[key]; this.M = this.set.list.length; this.ar = this.set.ar;
      this.dirty = true; this.lastF = -1;
      this.load();
    }

    layout() {
      const W = this.W = this.stage.clientWidth || innerWidth, H = this.H = this.stage.clientHeight || innerHeight, ar = this.ar;
      this.card = ar < 1 && !this.up;                             // an upright film on a wide screen: a tall panel
      let w, h, x, y;
      if (this.card) { h = H * .84; w = h * ar; x = W * .64 - w / 2; y = (H - h) / 2 + H * .02; }
      else { w = Math.max(W, H * ar); h = w / ar; x = (W - w) / 2; y = (H - h) / 2; }
      this.R0 = { x, y, w, h };
      Object.assign(this.plane.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
      this.sec.classList.toggle('is-card', this.card);
      // where the last picture goes while the details come up (wide screens only)
      if (this.mode === 'pdp' && !this.up) {
        if (this.card) { const th = H * .78, tw = th * ar; this.T = { x: W * .7 - tw / 2, y: (H - th) / 2 + H * .03, w: tw, h: th }; }
        else { const tw = Math.min(W * .54, H * .78 * ar), th = tw / ar; this.T = { x: W - tw - W * .045, y: (H - th) / 2 + H * .03, w: tw, h: th }; }
      } else this.T = null;
      const dpr = Math.min(devicePixelRatio || 1, 2), src = this.up ? 540 : (ar < 1 ? 720 : 1280);
      const cw = Math.round(Math.min(w * dpr, src * 1.25));
      if (this.cv.width !== cw) { this.cv.width = cw; this.cv.height = Math.round(cw / ar); this.dirty = true; }
      this.ui = '';
    }

    /* pictures: the first one, then every 8th (so the whole film can be scrubbed at once), then the rest */
    load() {
      const s = this.set;
      if (s.started) return;
      s.started = true;
      const M = s.list.length, coarse = [0];
      for (let k = 8; k < M - 1; k += 8) coarse.push(k);
      coarse.push(M - 1);
      const rest = [];
      for (let k = 1; k < M - 1; k++) if (k % 8) rest.push(k);
      // each picture is fetched as raw bytes; it is decoded off the main thread only when it is near the scroll
      const one = k => {
        const url = `${this.base}/${s.key}-${String(s.list[k]).padStart(3, '0')}.jpg`;
        if (!BLOBS) return new Promise(res => {
          const im = new Image(); im.decoding = 'async';
          im.onload = () => { s.imgs[k] = im; if (this.set === s) this.dirty = true; res(); };
          im.onerror = () => res(); im.src = url;
        });
        return fetch(url).then(r => r.ok ? r.blob() : null).then(b => {
          if (!b) return;
          s.imgs[k] = b;
          if (k === 0 || !s.bmp.size) return createImageBitmap(b).then(bm => { s.bmp.set(k, bm); if (this.set === s) this.dirty = true; });
        }).catch(() => {});
      };
      const pool = async (ks, n, prog) => {
        let j = 0, done = 0;
        await Promise.all(Array.from({ length: n }, async () => { while (j < ks.length) { await one(ks[j++]); done++; prog && prog(done / ks.length); } }));
      };
      s.first = one(0);
      s.coarse = s.first.then(() => pool(coarse.slice(1), lite ? 6 : 10, p => this.onprog && this.onprog(p)));
      // then the rest, always the picture nearest to where the visitor is now, so the part on screen turns sharp first
      const nearest = async () => {
        while (rest.length) {
          const at = this.set === s && this.lastF > 0 ? this.lastF + 3 : 0;
          let b = 0; for (let i = 1; i < rest.length; i++) if (Math.abs(rest[i] - at) < Math.abs(rest[b] - at)) b = i;
          await one(rest.splice(b, 1)[0]);
        }
      };
      s.coarse.then(() => { for (let i = 0; i < (lite ? 4 : 10); i++) nearest(); });
    }

    /* pictures near the current one are decoded ahead, off the main thread, and kept ready to draw;
       pictures further away are let go, so memory stays small however long the film is */
    warm(f, dir) {
      const s = this.set, M = this.M, W = this.up ? 10 : 12;
      if (!BLOBS) return;
      const lo = Math.max(0, Math.floor(f) - (dir < 0 ? W : 4)), hi = Math.min(M - 1, Math.ceil(f) + (dir < 0 ? 4 : W));
      for (const [k, b] of s.bmp) if (k < lo - 2 || k > hi + 2) { b.close && b.close(); s.bmp.delete(k); }
      const order = [];
      for (let d = 0; d <= W; d++) { const a = Math.round(f) + (dir < 0 ? -d : d), c = Math.round(f) - (dir < 0 ? -d : d); if (a >= lo && a <= hi) order.push(a); if (d && c >= lo && c <= hi) order.push(c); }
      for (const k of order) {
        if (s.pend.size >= 4) break;
        const im = s.imgs[k];
        if (!im || s.bmp.has(k) || s.pend.has(k)) continue;
        s.pend.add(k);
        createImageBitmap(im).then(b => { s.pend.delete(k); if (s.bmp.size > 40 || k < lo - 2 || k > hi + 2) { b.close && b.close(); return; } s.bmp.set(k, b); if (this.set === s && Math.abs(k - this.lastF) < 1.5) this.dirty = true; }, () => s.pend.delete(k));
      }
    }
    near(k) {
      const s = this.set;
      if (!BLOBS) { for (let d = 0; d < this.M; d++) { if (k - d >= 0 && s.imgs[k - d]) return s.imgs[k - d]; if (k + d < this.M && s.imgs[k + d]) return s.imgs[k + d]; } return; }
      let best = null, bd = 1e9;
      for (const [j, b] of s.bmp) { const d = Math.abs(j - k); if (d < bd) { bd = d; best = b; } }
      return best;
    }
    draw(f) {
      const f0 = Math.floor(f), t = f - f0, a = this.near(f0), ctx = this.ctx;
      if (!a) return false;
      const w = this.cv.width, h = this.cv.height;
      ctx.globalAlpha = 1; ctx.drawImage(a, 0, 0, w, h);
      if (t > .02 && f0 + 1 < this.M && this.set.bmp.has(f0 + 1)) { const b = this.set.bmp.get(f0 + 1); if (b && b !== a) { ctx.globalAlpha = t; ctx.drawImage(b, 0, 0, w, h); ctx.globalAlpha = 1; } }
      return true;
    }

    /* the plane's position: scroll p, how far the picture trails the scroll (vel), landing t */
    pose(p, vel) {
      const H = this.H, card = this.card, R0 = this.R0;
      let s = card ? 1 : 1.05, rx = 0, ry = 0, rz = 0, dz = 0, dx = 0, dy = 0, rad = card ? 6 : 0;
      if (!reduce) {
        const lean = clamp(vel * 520, -7, 7);
        rx += lean; s *= 1 - Math.min(.035, Math.abs(vel) * .9);
        ry += (card ? 7 : 1.6) * Math.sin(p * Math.PI * 2.2);
        rx += (card ? 2.5 : .8) * Math.sin(p * Math.PI * 3.1);
        if (fine) { ry += mx * (card ? 6 : 2.4); rx -= my * (card ? 4 : 1.6); }
        const k = smooth(clamp(this.iv));                       // the opening swing from deep in the dark
        s = mix(card ? .7 : .84, s, k); rx = mix(18, rx, k); ry = mix(card ? -24 : -6, ry, k); dz = mix(-420, dz, k); dy = mix(H * .06, dy, k);
      }
      let t = 0, shade = 0;
      if (p > this.END) {
        t = smooth(clamp((p - this.END) / ((this.mode === 'pdp' ? .95 : 1) - this.END)));
        if (this.mode === 'house') {                             // the film sinks back into the dark
          s *= mix(1, .66, t); rx += 16 * t; dy -= H * .05 * t; dz -= 120 * t; rad = mix(rad, 18, t); shade = t * .55;
        } else if (this.T) {                                     // wide screens: the flacon moves aside for the details
          const T = this.T, kk = T.w / R0.w;
          s = mix(s, kk, t); rx *= 1 - t; ry = mix(ry, -4 * (fine ? 1 + mx * .5 : 1), t); rz *= 1 - t; dz *= 1 - t;
          dx = mix(dx, T.x + T.w / 2 - (R0.x + R0.w / 2), t); dy = mix(dy, T.y + T.h / 2 - (R0.y + R0.h / 2), t);
          rad = mix(rad, 4 / kk, t);
        } else {                                                 // phones: the film steps back and dims under the details
          s *= mix(1, .94, t); shade = t * .66; rx *= 1 - t * .7;
        }
      }
      this.t = t;
      if (flat) {
        const sz = s * 1500 / (1500 - dz);
        this.plane.style.transform = `translate(${dx.toFixed(1)}px,${(dy - rx * 1.4).toFixed(1)}px) rotate(${(rz + ry * .06).toFixed(3)}deg) scale(${sz.toFixed(4)})`;
      } else {
        this.plane.style.transform = `translate3d(${dx.toFixed(1)}px,${dy.toFixed(1)}px,${dz.toFixed(1)}px) rotateX(${rx.toFixed(3)}deg) rotateY(${ry.toFixed(3)}deg) rotateZ(${rz.toFixed(3)}deg) scale(${s.toFixed(4)})`;
      }
      this.plane.style.opacity = reduce ? 1 : clamp(this.iv * 2).toFixed(3);
      const rs = rad.toFixed(1);
      if (rs !== this.rad) { this.rad = rs; this.plane.style.borderRadius = rs + 'px'; }
      if (this.glare && !flat) this.glare.style.transform = `translate3d(${(-ry * 2.2).toFixed(2)}%,0,0)`;
      if (this.shade) { const sh = shade.toFixed(3); if (sh !== this.sh) { this.sh = sh; this.shade.style.opacity = sh; } }
      return t;
    }

    ui_(p, f, t) {
      const fr = Math.round(1 + f / Math.max(1, this.M - 1) * 239);
      const key = fr + '|' + t.toFixed(2) + '|' + (p > .006);
      if (key === this.ui) return; this.ui = key;
      const capsOn = this.mode === 'house' || t < .08;
      for (const c of this.caps) {
        const on = capsOn && fr >= c.a && fr <= c.b && !(c.a === 1 && p > .012 && fr > c.b);
        if (on !== c.on) { c.on = on; c.el.classList.toggle('live', on); }
      }
      for (const r of this.rail) { const on = fr >= r.a && fr <= r.b; if (on !== r.on) { r.on = on; r.el.classList.toggle('on', on); } }
      if (this.count) this.count.textContent = String(fr).padStart(3, '0');
      if (this.bar) this.bar.style.transform = `scaleX(${clamp(p / this.END).toFixed(3)})`;
      this.sec.classList.toggle('moved', p > .006);
      if (this.land) this.sec.classList.toggle('landed', t > .5);
    }

    tick(now, dt) {
      const r = this.sec.getBoundingClientRect(), H = innerHeight;
      const vis = r.bottom > -60 && r.top < H + 60;
      R.classList.toggle('on-film', r.top <= 2 && r.bottom > H * .6);
      if (!vis) return;
      const total = Math.max(1, r.height - H);
      this.tp = clamp(-r.top / total);
      const ease = e => 1 - Math.pow(1 - e, dt * 60);
      this.sp += (this.tp - this.sp) * (reduce ? 1 : ease(Z.lenis ? .2 : .13));
      if (Math.abs(this.tp - this.sp) < 2e-5) this.sp = this.tp;
      if (this.iv < 1 && this.t0) this.iv = Math.min(1, (now - this.t0) / 1500);
      const f = clamp(this.sp / this.END) * (this.M - 1);
      this.warm(f, this.tp - this.sp);
      if (this.dirty || Math.abs(f - this.lastF) > .008) { if (this.draw(f)) { this.lastF = f; this.dirty = false; } }
      const t = this.pose(this.sp, this.tp - this.sp);
      this.ui_(this.sp, f, t);
    }
  }

  /* Phones and tablets: the same section, one screen tall, with the film playing by itself in it (muted, inline).
     The home film loops. A product's film plays once, then its details come up over the last picture, with a button
     to watch again. Should the phone refuse to start it (iPhone's Low Power Mode does), a play button waits in the
     middle and the first touch anywhere starts it too. If there is no video for a film, it falls back to scrolling. */
  const ICON = {
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6v12M15 6v12"/></svg>',
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="fill" d="M9 6.5v11l9-5.5z"/></svg>',
    again: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.5 12a6.5 6.5 0 1 0 2-4.7M7.6 3.6v3.9h3.9"/></svg>'
  };
  class Movie {
    constructor(sec, fail) {
      this.sec = sec; this.mode = sec.dataset.mode; this.t0 = 0; this.iv = 0; this.held = false; this.done = false; this.seen = true; this.state = '';
      this.plane = sec.querySelector('.plane'); this.shade = sec.querySelector('.shade');
      this.caps = [...sec.querySelectorAll('.cap')].map(el => {
        const d = el.dataset, own = d.va !== undefined;
        return { el, a: own ? +d.va : (+d.a - 1) / 24, b: own ? +d.vb : +d.b / 24, on: false };
      });
      const v = this.v = D.createElement('video');
      v.muted = v.defaultMuted = true; v.playsInline = true; v.preload = 'auto'; v.loop = this.mode === 'house'; v.tabIndex = -1;
      for (const a of ['muted', 'playsinline', 'webkit-playsinline', 'disablepictureinpicture', 'disableremoteplayback']) v.setAttribute(a, '');
      v.setAttribute('aria-hidden', 'true');
      sec.querySelector('canvas').remove();
      this.plane.prepend(v);
      const b = this.btn = D.createElement('button');
      b.type = 'button'; b.className = 'vctl';
      b.addEventListener('click', () => {
        if (this.done) { this.done = false; this.held = false; v.currentTime = 0; this.play(); }
        else if (v.paused) { this.held = false; this.play(); }
        else { this.held = true; v.pause(); }
      });
      sec.querySelector('.stage').appendChild(b);
      v.addEventListener('ended', () => { this.done = true; });
      this.first = new Promise(res => {
        v.addEventListener('loadeddata', () => res(), { once: true });
        v.addEventListener('playing', () => res(), { once: true });
        v.addEventListener('error', () => { if (!this.dead) { this.dead = true; v.remove(); b.remove(); this.plane.prepend(D.createElement('canvas')); fail(this); } res(); });
        setTimeout(res, 5000);                                  // a slow connection still gets in, to the first picture
      });
      this.pick();
      addEventListener('resize', () => this.pick());
      new IntersectionObserver(es => { this.seen = es[es.length - 1].isIntersecting; this.sync(); }, { threshold: .2 }).observe(sec);
      const back = () => this.sync();
      D.addEventListener('visibilitychange', back); addEventListener('pageshow', back);
      for (const e of ['touchend', 'click']) D.addEventListener(e, ev => { if (this.refused && !b.contains(ev.target)) this.play(); }, { passive: true });
      this.play();
    }
    /* the upright film on an upright screen, the wide one on a wide screen; turning the phone keeps the place */
    pick() {
      const shape = innerWidth / innerHeight < .85 ? 'p' : 'w', v = this.v, ds = this.sec.dataset;
      if (this.dead || shape === this.shape) return;
      const at = this.shape ? v.currentTime : 0, turned = !!this.shape;
      this.shape = shape;
      if (shape === 'p') v.poster = `${ds.base}/p-001.jpg`; else if (+ds.ar > 1) v.poster = `${ds.base}/d-001.jpg`; else v.removeAttribute('poster');
      v.src = `${ds.video}-${shape}.mp4?v=${ds.v}`;
      if (turned) {
        v.addEventListener('loadedmetadata', () => { v.currentTime = this.done ? Math.max(0, v.duration - .05) : at; }, { once: true });
        if (!this.done) this.sync(); else v.load();
      }
    }
    play() {
      const p = this.v.play();
      if (p) p.then(() => { this.refused = false; }, e => { if (e && e.name === 'NotAllowedError') this.refused = true; });
    }
    sync() {                                                     // off the screen the film rests, and goes on when it is back
      if (this.dead || this.done) return;
      if (!this.seen || D.hidden) this.v.pause(); else if (!this.held && !this.refused && this.v.paused) this.play();
    }
    start() { this.t0 = performance.now(); if (!this.refused && this.v.currentTime > .15) this.v.currentTime = 0; }
    tick(now) {
      const r = this.sec.getBoundingClientRect();
      R.classList.toggle('on-film', r.top <= 2 && r.bottom > innerHeight * .6);
      if (this.dead || !this.t0 || r.bottom < -60) return;
      if (this.iv < 1) { this.iv = Math.min(1, (now - this.t0) / 900); this.plane.style.opacity = this.iv.toFixed(3); }
      const v = this.v, t = v.currentTime, end = this.done && this.mode === 'pdp';
      for (const c of this.caps) {
        const on = !end && t >= c.a && t < c.b;
        if (on !== c.on) { c.on = on; c.el.classList.toggle('live', on); }
      }
      this.sec.classList.toggle('landed', end);
      this.sec.classList.toggle('moved', end || scrollY > 30);
      if (this.shade) this.shade.style.opacity = end ? .62 : 0;
      const s = end ? 'again' : (this.refused || this.held) && v.paused ? 'play' : 'pause';
      if (s !== this.state) {
        this.state = s; this.btn.innerHTML = ICON[s];
        this.btn.setAttribute('aria-label', { again: 'Watch the film again', play: 'Play the film', pause: 'Pause the film' }[s]);
      }
      this.btn.classList.toggle('big', s === 'play' && !!this.refused);
    }
  }

  const VID = R.classList.contains('vid') && 'IntersectionObserver' in window;
  if (!VID) R.classList.remove('vid');
  const films = [...D.querySelectorAll('[data-film]')].map(s => VID && s.dataset.video ? new Movie(s, m => {
    R.classList.remove('vid');                                  // no video for this film: scroll through its pictures instead
    const f = films[films.indexOf(m)] = new Film(s);
    if (opened) f.t0 = performance.now(); else wait(f);
  }) : new Film(s));
  if (!films.length) return;

  /* the loader waits for the first film's first pictures (a coarse pass through the whole film) */
  const fill = D.getElementById('ldFill'), pc = D.getElementById('ldPc');
  let shown = 0, target = 0, opened = false;
  const open = () => {
    if (opened) return; opened = true;
    R.classList.add('loaded');
    setTimeout(() => { films.forEach(f => f.start ? f.start() : f.t0 = performance.now()); Z.ready(); }, reduce ? 0 : 380);
  };
  function wait(lead) {
    if (lead.v) { target = .7; lead.first.then(() => { if (!lead.dead) target = 1; }); return; }
    lead.onprog = p => { target = Math.max(target, p); };
    lead.set.coarse.then(() => { target = 1; });
    setTimeout(() => lead.set.first.then(() => { target = 1; }), 6000);     // a slow connection still gets in
  }
  wait(films[0]);
  let last = performance.now();
  Z.tick(now => {
    const dt = Math.min(.1, (now - last) / 1000) || .016; last = now;
    if (!opened) {
      shown += (target - shown) * Math.min(1, dt * 6);
      if (fill) fill.style.transform = `scaleY(${shown.toFixed(3)})`;
      if (pc) pc.textContent = Math.round(shown * 100);
      if (target >= 1 && shown > .985) open();
    }
    mx += (tmx - mx) * Math.min(1, dt * 3); my += (tmy - my) * Math.min(1, dt * 3);
    for (const f of films) f.tick(now, dt);
  });
})();
