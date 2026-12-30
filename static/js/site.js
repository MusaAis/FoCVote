(() => {
  const d = document, root = d.documentElement;
  const reduced = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const isDark = () => (root.dataset.t || (matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light')) === 'dark';

  // Mobile menu
  const bg = d.getElementById('bg'), nv = d.getElementById('nv');
  if (bg && nv) {
    const setOpen = open => { nv.classList.toggle('open', open); bg.setAttribute('aria-expanded', String(open)); };
    bg.onclick = () => setOpen(!nv.classList.contains('open'));
    d.addEventListener('keydown', e => { if (e.key === 'Escape' && nv.classList.contains('open')) { setOpen(false); bg.focus(); } });
  }

  // Theme toggle (the choice is remembered; aria-pressed is true while dark mode is on)
  const tg = d.getElementById('tg');
  if (tg) {
    const sync = () => tg.setAttribute('aria-pressed', String(isDark()));
    tg.onclick = () => {
      const next = isDark() ? 'light' : 'dark';
      root.dataset.t = next;
      try { localStorage.t = next; } catch (e) {}
      sync();
    };
    sync();
  }

  // Reveal on scroll
  const io = new IntersectionObserver(es => es.forEach(x => {
    if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); }
  }), { threshold: .12 });
  d.querySelectorAll('.rv').forEach(e => io.observe(e));

  // Typewriter roles
  const r = d.getElementById('rl');
  if (r) {
    const roles = JSON.parse(r.dataset.roles);
    let i = 0, j = 0, del = 0;
    if (reduced) r.textContent = roles[0];
    else (function tick() {
      const w = roles[i];
      j += del ? -1 : 1;
      r.textContent = w.slice(0, j);
      let wait = del ? 35 : 70;
      if (!del && j == w.length) { del = 1; wait = 1600; }
      else if (del && j == 0) { del = 0; i = (i + 1) % roles.length; wait = 300; }
      setTimeout(tick, wait);
    })();
  }

  // Particle canvas: only animates while it is on screen
  const c = d.getElementById('pt');
  if (c && !reduced) {
    const x = c.getContext('2d');
    let W, H, pts = [], visible = true, running = false, k;
    const size = () => {
      W = c.width = c.offsetWidth; H = c.height = c.offsetHeight;
      pts = Array.from({ length: Math.min(70, W / 18 | 0) }, () => ({
        x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - .5) * .35, vy: (Math.random() - .5) * .35 }));
    };
    const frame = () => {
      if (!visible) { running = false; return; }
            x.clearRect(0, 0, W, H); x.fillStyle = k; x.strokeStyle = k;
      pts.forEach((p, a) => {
        p.x = (p.x + p.vx + W) % W; p.y = (p.y + p.vy + H) % H;
        x.globalAlpha = .8; x.beginPath(); x.arc(p.x, p.y, 1.6, 0, 6.3); x.fill();
        for (let b = a + 1; b < pts.length; b++) {
          const q = pts[b], m = Math.hypot(p.x - q.x, p.y - q.y);
          if (m < 120) { x.globalAlpha = (1 - m / 120) * .35; x.beginPath(); x.moveTo(p.x, p.y); x.lineTo(q.x, q.y); x.stroke(); }
        }
      });
      requestAnimationFrame(frame);
    };
    const start = () => { k = getComputedStyle(root).getPropertyValue('--ac').trim(); if (!running) { running = true; requestAnimationFrame(frame); } };
    size(); let last = innerWidth;
    // Phones fire resize when the address bar hides; only a new width matters.
    addEventListener('resize', () => { if (innerWidth !== last) { last = innerWidth; size(); } });
    new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) start(); }).observe(c);
    start();
  }

  // Header shadow, back-to-top button, current page in the nav
  const nav = d.querySelector('.nav'), b = d.createElement('button');
  b.className = 'btn top-btn'; b.textContent = '↑'; b.setAttribute('aria-label', 'Back to top');
  b.onclick = () => scrollTo({ top: 0, behavior: 'smooth' });
  d.body.appendChild(b);
  const update = () => { if (nav) nav.classList.toggle('sc', scrollY > 30); b.classList.toggle('vis', scrollY > 600); };
  update(); addEventListener('scroll', update, { passive: true });
  d.querySelectorAll('#nv a, .sub a').forEach(a => {
    const p = a.getAttribute('href');
    // Home pages of a section match exactly; other links also match their sub-pages.
    const exact = ['/', '/system/'].includes(p) || (p === '/committee/' && a.closest('.sub'));
    if (exact ? location.pathname === p : location.pathname.startsWith(p)) a.classList.add('on');
  });
})();

// Countdowns, using the server's clock so a wrong phone clock does not matter.
(() => {
  const d = document, clocks = d.querySelectorAll('.clock');
  if (!clocks.length) return;
  const skew = Number(d.body.dataset.now) * 1000 - Date.now();
  const two = n => String(n).padStart(2, '0');
  const tick = () => clocks.forEach(c => {
    const s = Math.floor(c.dataset.until - (Date.now() + skew) / 1000);
    if (s <= 0) { c.textContent = c.dataset.done; return; }
    const days = Math.floor(s / 86400);
    c.textContent = c.dataset.label + ' ';
    const b = d.createElement('b');
    b.textContent = (days ? days + 'd ' : '') + two(Math.floor(s / 3600) % 24) + ':' + two(Math.floor(s / 60) % 60) + ':' + two(s % 60);
    c.appendChild(b);
  });
  tick(); setInterval(tick, 1000);
})();

// Live turnout. Stops after 10 idle minutes so the 30 minute logout still works.
(() => {
  const d = document, note = d.getElementById('fresh');
  if (!d.querySelector('[data-live]')) return;
  let touched = Date.now(), busy = false;
  ['pointerdown', 'keydown', 'scroll'].forEach(e => addEventListener(e, () => { touched = Date.now(); }, { passive: true }));
  const say = text => { if (note && note.textContent !== text) note.textContent = text; };
  setInterval(async () => {
    if (d.hidden || busy) return;
    if (Date.now() - touched > 600000) { say('Paused. Touch the screen to resume updates.'); return; }
    busy = true;
    try {
      const r = await fetch(location.href, { cache: 'no-store' });
      if (!r.ok || r.redirected) throw new Error();
      const page = new DOMParser().parseFromString(await r.text(), 'text/html');
      let changed = false;
      d.querySelectorAll('[data-live]').forEach(old => {
        const next = page.querySelector('[data-live="' + old.dataset.live + '"]');
        if (!next || next.dataset.state !== old.dataset.state) changed = true;
        else if (next.innerHTML !== old.innerHTML) old.innerHTML = next.innerHTML;
      });
      const typing = [...d.querySelectorAll('textarea')].some(t => t.value);
      if (changed && !typing) location.reload();
      say(changed ? 'The election status changed. Refresh after sending your note.' : 'Updates on its own every 15 seconds.');
    } catch (e) { say('Could not update. Check your connection.'); }
    busy = false;
  }, 15000);
})();

// Show that a tap was received, and ignore a second tap while the page loads.
document.addEventListener('submit', e => {
  const f = e.target;
  if (f.dataset.sent) { e.preventDefault(); return; }
  f.dataset.sent = '1';
  if (e.submitter) e.submitter.classList.add('busy');
});
addEventListener('pageshow', () => {
  document.querySelectorAll('form[data-sent]').forEach(f => delete f.dataset.sent);
  document.querySelectorAll('.busy').forEach(b => b.classList.remove('busy'));
});

// New election page: add one more candidate block.
(function () {
  var more = document.getElementById('more');
  if (!more) return;
  more.addEventListener('click', function () {
    var total = document.getElementById('id_c-TOTAL_FORMS');
    if (+total.value >= 30) return;
    var html = document.getElementById('row').innerHTML.replace(/__prefix__/g, total.value);
    document.getElementById('rows').insertAdjacentHTML('beforeend', html);
    total.value = +total.value + 1;
  });
})();
