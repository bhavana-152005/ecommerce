"use strict";
/* The moving parts of the home page. app.js calls these and keeps the function each
   one returns, which stops it when the visitor moves to another page.
   Only opacity and transform ever change, so the browser never has to redraw anything. */

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const smooth = t => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); };

/* The premiere: the film, then a few portraits, each dissolving slowly into the next as
   the visitor scrolls. A soft spring follows the scroll position, so a jumpy wheel still glides. */
function startPremiere(root) {
  const scenes = [...root.querySelectorAll(".scene")], shots = scenes.map(s => s.querySelector(".shot")), words = scenes.map(s => s.querySelector(".words"));
  const last = scenes.length - 1;
  const [film, second] = root.querySelectorAll("video");
  let playing = false, warming = true;
  let top = 0, span = 1, at = -1, speed = 0, frame = 0, before = 0, near = true, alive = true;

  function measure() {
    top = root.getBoundingClientRect().top + scrollY;
    span = Math.max(1, root.offsetHeight - innerHeight);
    at = -1;
    wake();
  }
  function place() {
    scenes.forEach((s, i) => {
      // every scene rests for a while, then the next one dissolves in over it
      const come = i ? smooth((at - (i - 1) - .3) / .6) : 1, leave = i < last ? smooth((at - i - .3) / .6) : 0;
      const seen = come > 0 && leave < 1;
      s.style.visibility = seen ? "visible" : "hidden";
      s.style.pointerEvents = come > .6 && leave < .5 ? "" : "none";
      if (second && s.contains(second)) {  // the earlier film plays once, when its scene arrives
        if (come > .35 && leave < .7) { if (!playing) { playing = true; second.play().catch(() => {}); } }
        else if (playing) { playing = false; second.pause(); }
      }
      if (!i && !warming) { if (leave < 1 && film.paused) film.play().catch(() => {}); else if (leave === 1 && !film.paused) film.pause(); }
      if (!seen) return;
      s.style.opacity = come;
      shots[i].style.transform = `scale(${1.05 - .05 * come + .025 * leave})`;
      words[i].style.transform = `translate3d(0,${(1 - come) * 34 - leave * 22}px,0)`;
      words[i].style.opacity = clamp((come - .5) * 2) * (1 - clamp(leave * 2.4)); // one voice at a time
    });
  }
  function draw(now) {
    frame = 0;
    if (!alive || !near) return;
    const goal = clamp((scrollY - top) / span) * last, dt = Math.min(48, now - before || 16);
    before = now;
    if (at < 0) { at = goal; speed = 0; }
    for (let left = dt / 1000; left > 0; left -= .004) {
      const s = Math.min(.004, left);
      speed += ((goal - at) * 60 - speed * 15.5) * s;
      at += speed * s;
    }
    if (Math.abs(goal - at) < .0006 && Math.abs(speed) < .003) { at = goal; speed = 0; }
    place();
    if (at !== goal) wake();
  }
  function wake() { if (!frame && alive && near) { if (at < 0 || !speed) before = performance.now() - 16; frame = requestAnimationFrame(draw); } }
  const seen = new IntersectionObserver(([e]) => { near = e.isIntersecting; if (!near && !warming) { film.pause(); second?.pause(); playing = false; } at = near ? -1 : at; wake(); });
  // Keyboard users: show the scene whose link gets focus.
  const focus = e => {
    const i = scenes.findIndex(s => s.contains(e.target));
    if (i >= 0 && e.target.matches(":focus-visible")) scrollTo({top: top + span * i / last});
  };
  root.addEventListener("focusin", focus);
  /* The first time a browser blends the film, the portraits and the dressing-room figures
     it has to prepare them, which would freeze the first scroll. While the title card still
     covers the stage, they are all drawn once behind it. */
  const card = root.querySelector(".title-card"), pictures = [...root.querySelectorAll(".shot img")];
  const frames = n => new Promise(done => { const next = () => n-- > 0 ? requestAnimationFrame(next) : done(); next(); });
  async function warmUp() {
    const enough = new Promise(done => setTimeout(done, card ? 1500 : 0)); // long enough to be read, never a flash
    const guests = [...document.querySelectorAll(".salon .figure")].filter(f => f.style.visibility === "visible");
    const ready = Promise.all([...pictures, ...guests.map(g => g.firstElementChild)].map(img => img.decode())).catch(() => {});
    const starting = Promise.all([film, second].map(v => v.play())).then(() => frames(3)).catch(() => {}); // both films start once, so neither stutters later
    await Promise.race([Promise.all([ready, starting]), new Promise(done => setTimeout(done, 1500))]);
    if (card && alive && scrollY - top < 20) {
      const copies = guests.map(g => { const c = g.cloneNode(true); c.className = "figure"; c.tabIndex = -1; c.style.left = "50%"; return c; });
      root.querySelector(".stage").append(...copies);
      card.style.zIndex = 60;
      for (const k of [.5, .97, .3]) {
        scenes.forEach((s, i) => { s.style.visibility = "visible"; if (i) s.style.opacity = k; shots[i].style.transform = `scale(${1 + k / 20})`; words[i].style.opacity = k; });
        copies.forEach(c => { c.style.transform += " translateZ(0)"; c.style.opacity = k; });
        await frames(3);
      }
      copies.forEach(c => c.remove());
    }
    await enough;
    if (!alive) return;
    second.pause();
    second.currentTime = 0;
    warming = false;
    at = -1;
    wake();
    film.pause();
    film.currentTime = 0;
    card?.classList.add("away");
    await new Promise(done => setTimeout(done, card ? 500 : 0));
    if (alive) film.play().catch(() => {}); // if the browser blocks it, the first picture stays
  }
  addEventListener("scroll", wake, {passive: true});
  addEventListener("resize", measure);
  seen.observe(root);
  measure();
  warmUp();
  return () => {
    alive = false;
    cancelAnimationFrame(frame);
    seen.disconnect();
    removeEventListener("scroll", wake);
    removeEventListener("resize", measure);
  };
}

/* The dressing room: complete looks on a slowly revolving stage. One number, "turn",
   decides where every figure stands, so turning is one unbroken movement in either direction. */
function startSalon(root, looks, still, onChange) {
  const room = root.querySelector(".room"), figures = [...root.querySelectorAll(".figure")], hold = root.querySelector(".hold");
  const count = looks.length;
  let turn = 0, goal = 0, speed = 0, frame = 0, before = 0, visible = false, alive = true, current = -1, timer = 0, paused = still;
  let held = false, moved = 0, startX = 0, startTurn = 0, high = 0, reach = 0, side = 2;

  const gap = i => { let d = ((i - turn) % count + count) % count; return d > count / 2 ? d - count : d; };
  function measure() {
    const wide = room.clientWidth;
    high = room.clientHeight * .95;
    side = wide < 700 ? 1 : 2;
    reach = wide < 700 ? wide * .52 : Math.min(wide * .43, 640);
    looks.forEach((l, i) => {
      const h = Math.min(high, wide * .86 / l.ratio), w = h * l.ratio;
      l.shift = -w * l.centre;
      figures[i].style.height = h + "px";
      figures[i].style.width = w + "px";
      figures[i].style.transformOrigin = l.centre * 100 + "% 100%";
    });
    place();
  }
  function place() {
    looks.forEach((l, i) => {
      const d = gap(i), away = Math.abs(d), f = figures[i];
      const shown = clamp((side + .75 - away) / .75);
      f.style.visibility = shown ? "visible" : "hidden";
      if (!shown) return;
      const angle = clamp(away / (side + .75)) * Math.PI * .62, back = (1 - Math.cos(angle)) / (1 - Math.cos(Math.PI * .62));
      const x = Math.sign(d) * Math.sin(Math.min(angle, Math.PI / 2)) * reach, size = 1 - .36 * smooth(Math.min(1, away)) - .16 * smooth(away - 1);
      f.style.transform = `translate3d(${l.shift + x}px,${-high * .13 * back}px,0) scale(${size})`;
      f.style.opacity = shown * (1 - .3 * smooth(Math.min(1, away)) - .3 * smooth(away - 1));
      const z = 20 - Math.round(away * 2);
      if (f.z !== z) f.style.zIndex = f.z = z;
    });
    const now = ((Math.round(turn) % count) + count) % count;
    if (now === current) return;
    current = now;
    onChange(now);
    figures.forEach((f, i) => { f.tabIndex = i !== now && Math.abs(gap(i)) <= side + .5 ? 0 : -1; });
    // fetch the looks that come next, so none of them appears late
    for (let k = -4; k <= 4; k++) {
      const img = figures[(now + k + count * 4) % count].firstElementChild;
      if (img.dataset.src) { img.src = img.dataset.src; delete img.dataset.src; }
    }
  }
  function draw(now) {
    frame = 0;
    if (!alive || !visible) return;
    let left = Math.min(.05, (now - before) / 1000 || .016);
    before = now;
    // a critically damped spring: it sets off gently, glides and settles without a bounce
    for (; left > 0; left -= .008) {
      const dt = Math.min(.008, left);
      speed += ((goal - turn) * (held ? 90 : 9) - speed * (held ? 19 : 6)) * dt;
      turn += speed * dt;
    }
    if (!held && Math.abs(goal - turn) < .0005 && Math.abs(speed) < .0015) { turn = goal; speed = 0; }
    place();
    if (held || turn !== goal) wake();
  }
  function wake() { if (!frame && alive && visible) { if (!speed) before = performance.now(); frame = requestAnimationFrame(draw); } }
  function step(by) {
    goal = Math.round(goal) + by;
    if (still) { turn = goal; place(); } else wake();
  }
  function later(wait) {
    clearTimeout(timer);
    if (paused || !visible) return;
    timer = setTimeout(() => {
      if (!held && !root.matches(":focus-within") && !document.hidden) step(1);
      later(5200);
    }, wait);
  }
  const touched = () => later(12000);
  root.querySelectorAll("[data-step]").forEach(b => { b.onclick = () => { step(+b.dataset.step); touched(); }; });
  figures.forEach((f, i) => { f.onclick = () => { if (moved <= 6) { step(Math.round(gap(i) + turn - Math.round(goal))); touched(); } }; });
  hold.hidden = still;
  hold.onclick = () => { paused = !paused; hold.textContent = paused ? "Play" : "Pause"; hold.setAttribute("aria-pressed", paused); later(1200); };
  room.addEventListener("pointerdown", e => { held = true; moved = 0; startX = e.clientX; startTurn = goal; });
  const drag = e => {
    if (!held) return;
    moved = Math.max(moved, Math.abs(e.clientX - startX));
    if (moved > 6 && !still) { goal = startTurn - (e.clientX - startX) / (reach * .75); wake(); }
  };
  const release = e => {
    if (!held) return;
    held = false;
    if (moved > 6) { const by = Math.round(goal - startTurn) || (Math.abs(e.clientX - startX) > 34 ? -Math.sign(e.clientX - startX) : 0); goal = startTurn; step(by); }
    touched();
  };
  room.addEventListener("dragstart", e => e.preventDefault());
  const others = [["pointermove", drag], ["pointerup", release], ["pointercancel", release], ["resize", measure]];
  others.forEach(([n, f]) => addEventListener(n, f, {passive: true}));
  const seen = new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    if (visible) { wake(); later(4200); } else clearTimeout(timer);
  }, {threshold: [0, .3]});
  seen.observe(root);
  measure();
  return () => {
    alive = false;
    clearTimeout(timer);
    cancelAnimationFrame(frame);
    seen.disconnect();
    others.forEach(([n, f]) => removeEventListener(n, f));
  };
}

/* Gold paper butterflies falling over the staircase. Each wing beat is drawn once
   and reused, so a whole cloud of them costs very little. */
function startFlutter(canvas) {
  const pen = canvas.getContext("2d"), colours = ["#e9cf8d", "#cfa85a", "#f6efe2", "#f0a7a0", "#e8a13d"], beats = 9, size = 48;
  const cards = colours.map(c => Array.from({length: beats}, (_, b) => {
    const s = document.createElement("canvas"), p = s.getContext("2d"), open = .16 + .84 * Math.abs(Math.cos(b / beats * Math.PI));
    s.width = s.height = size;
    p.translate(size / 2, size / 2);
    for (const side of [-1, 1]) {
      p.save();
      p.scale(side * open, 1);
      p.globalAlpha = side < 0 ? 1 : .82;
      p.fillStyle = c;
      p.beginPath();
      p.moveTo(0, 2); p.bezierCurveTo(4, -18, 20, -21, 21, -11); p.bezierCurveTo(21, -3, 10, 1, 0, 2);
      p.moveTo(0, 2); p.bezierCurveTo(9, 2, 17, 6, 14, 13); p.bezierCurveTo(11, 19, 3, 13, 0, 2);
      p.fill();
      p.restore();
    }
    return s;
  }));
  let w, h, dots = [], frame = 0, visible = false, alive = true, before = 0;
  function measure() {
    const dense = Math.min(devicePixelRatio || 1, 1.5);
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = w * dense; canvas.height = h * dense;
    pen.setTransform(dense, 0, 0, dense, 0, 0);
    dots = Array.from({length: Math.round(clamp(w * h / 52000, 8, 22))}, (_, i) => ({
      x: Math.random() * w, y: Math.random() * h, near: .3 + Math.random() ** 2 * .7, phase: Math.random() * 7, beat: Math.random() * beats, tilt: Math.random() * 6, kind: i % colours.length}));
  }
  function draw(now) {
    frame = 0;
    if (!alive || !visible) return;
    const dt = Math.min(.05, (now - before) / 1000 || .016);
    before = now;
    pen.clearRect(0, 0, w, h);
    for (const d of dots) {
      d.phase += dt * 1.1;
      d.beat += dt * (7 + d.near * 5);
      d.y += dt * (16 + d.near * 34 + Math.sin(d.phase * 1.7) * 9);
      d.x += dt * Math.sin(d.phase) * 26;
      if (d.y > h + 30) { d.y = -30; d.x = Math.random() * w; }
      const s = size * d.near * .62;
      pen.globalAlpha = .35 + d.near * .6;
      pen.translate(d.x, d.y);
      pen.rotate(Math.sin(d.phase + d.tilt) * .7);
      pen.drawImage(cards[d.kind][Math.floor(d.beat) % beats], -s / 2, -s / 2, s, s);
      const k = canvas.width / w;
      pen.setTransform(k, 0, 0, k, 0, 0);
    }
    frame = requestAnimationFrame(draw);
  }
  const seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible && !frame) { before = performance.now(); frame = requestAnimationFrame(draw); } });
  addEventListener("resize", measure);
  measure();
  seen.observe(canvas);
  return () => { alive = false; cancelAnimationFrame(frame); seen.disconnect(); removeEventListener("resize", measure); };
}

/* Pictures lean towards the pointer and catch the light. */
if (matchMedia("(hover: hover)").matches && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  let leaning = null;
  document.addEventListener("pointermove", e => {
    const el = e.target.closest?.(".card .tile, .know .frame");
    if (leaning && leaning !== el) { leaning.classList.remove("lean"); leaning = null; }
    if (!el) return;
    leaning = el;
    const b = el.getBoundingClientRect(), x = (e.clientX - b.left) / b.width, y = (e.clientY - b.top) / b.height;
    el.classList.add("lean");
    el.style.setProperty("--ry", (x - .5) * 16 + "deg");
    el.style.setProperty("--rx", (.5 - y) * 12 + "deg");
    el.style.setProperty("--gx", x * 100 + "%");
    el.style.setProperty("--gy", y * 100 + "%");
  }, {passive: true});
}
