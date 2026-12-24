"use strict";
/* The 3D parts of the home page. app.js calls these and keeps the function each
   one returns, which stops it when the visitor moves to another page. */

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const ease = t => t < .5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2;

/* The film plays on two doors. Scrolling opens them and walks through the gallery. */
function startWalk(root) {
  const stage = root.querySelector(".stage"), world = root.querySelector(".world"), video = root.querySelector("video");
  const doors = [...root.querySelectorAll(".door")], paints = doors.map(d => d.querySelector("canvas"));
  const pictures = [...root.querySelectorAll(".hung")], text = root.querySelector(".film-text"), end = root.querySelector(".end-wall");
  const poster = new Image();
  let vw, vh, wall, gap, length, frame, alive = true, near = false, last = -1, mx = 0, my = 0, px = 0, py = 0;

  function measure() {
    vw = stage.clientWidth;
    vh = stage.clientHeight;
    wall = clamp(vw * .6, 230, 780);
    gap = clamp(vw * .5, 420, 640);
    length = 700 + pictures.length * gap + 500;
    const width = Math.min(vw * .66, vh * .5, 430);
    root.style.setProperty("--wall", wall + "px");
    root.style.setProperty("--length", length + "px");
    root.style.setProperty("--picture", width + "px");
    pictures.forEach((p, i) => {
      const side = i % 2 ? 1 : -1;
      p.z = -(620 + i * gap);
      p.style.transform = `translate(-50%,-50%) translate3d(${side * wall * .9}px,0,${p.z}px) rotateY(${-side * 56}deg)`;
    });
    end.style.transform = `translate(-50%,-50%) translateZ(${-length}px)`;
    paints.forEach(c => { c.width = Math.ceil(vw / 2); c.height = vh; });
    last = -1;
    wake();
  }

  function paint() {
    const source = video.readyState > 1 ? video : poster.complete && poster.naturalWidth ? poster : null;
    if (!source) return;
    const crop = 14, sw = 1248, sh = 704 - crop; // the film has a pale line along its top edge
    const scale = Math.max(vw / sw, vh / sh), w = vw / scale, h = vh / scale;
    const x = (sw - w) * (vw < 821 ? .7 : .6), y = crop + (sh - h) * .2;
    paints.forEach((c, i) => c.getContext("2d").drawImage(source, x + i * w / 2, y, w / 2, h, 0, 0, c.width, c.height));
  }

  function draw() {
    frame = 0;
    if (!alive || !near) return;
    const box = root.getBoundingClientRect(), progress = clamp(-box.top / Math.max(1, box.height - vh));
    px += (mx - px) * .08;
    py += (my - py) * .08;
    const playing = !video.paused && !video.ended, drifting = Math.abs(mx - px) + Math.abs(my - py) > .002;
    if (playing || last < 0) paint();
    if (progress !== last || drifting) {
      const open = ease(clamp(progress / .17));
      doors[0].style.transform = `rotateY(${open * 112}deg)`;
      doors[1].style.transform = `rotateY(${-open * 112}deg)`;
      doors.forEach(d => { d.style.visibility = open > .995 ? "hidden" : "visible"; });
      text.style.opacity = 1 - clamp(progress / .06);
      text.style.visibility = progress > .06 ? "hidden" : "visible";
      const camera = clamp((progress - .07) / .9) * (length - 60);
      world.style.transform = `rotateX(${-py * 1.6}deg) rotateY(${px * 3}deg) translateZ(${camera}px)`;
      pictures.forEach(p => {
        const z = p.z + camera;
        p.style.visibility = z < 560 && z > -3400 ? "visible" : "hidden";
      });
      stage.classList.toggle("arrived", progress > .93);
      last = progress;
    }
    if (playing || drifting) wake();
  }
  function wake() { if (!frame && alive) frame = requestAnimationFrame(draw); }
  const move = e => { mx = e.clientX / innerWidth * 2 - 1; my = e.clientY / innerHeight * 2 - 1; wake(); };
  const seen = new IntersectionObserver(([e]) => { near = e.isIntersecting; if (near) wake(); });

  // Keyboard users: bring a picture into view when it gets focus.
  root.addEventListener("focusin", e => {
    const p = e.target.closest(".hung"), at = p ? clamp((-p.z - 330) / (length - 60)) * .9 + .07 : e.target.closest(".end-wall") ? 1 : -1;
    if (at >= 0 && e.target.matches(":focus-visible")) scrollTo({top: root.offsetTop + at * (root.offsetHeight - vh)});
  });
  poster.onload = () => { last = -1; wake(); };
  poster.src = video.poster;
  for (const name of ["play", "seeked", "loadeddata"]) video.addEventListener(name, () => { last = -1; wake(); });
  addEventListener("scroll", wake, {passive: true});
  addEventListener("resize", measure);
  if (matchMedia("(hover: hover)").matches) stage.addEventListener("pointermove", move, {passive: true});
  seen.observe(root);
  near = true;
  measure();
  video.play().catch(() => {}); // if the browser blocks it, the first frame stays
  return () => {
    alive = false;
    cancelAnimationFrame(frame);
    seen.disconnect();
    removeEventListener("scroll", wake);
    removeEventListener("resize", measure);
  };
}

/* A turning ring of gowns: drag, swipe, use the buttons or the Tab key. */
function startRing(root, onChange) {
  const ring = root.querySelector(".ring"), cards = [...ring.children], step = 360 / cards.length;
  let angle = 0, goal = 0, frame = 0, visible = false, held = false, moved = 0, startX = 0, startGoal = 0, current = -1, before = 0, alive = true;
  function size() {
    const w = cards[0].offsetWidth, r = w / 2 / Math.tan(Math.PI / cards.length) + w * .16;
    root.style.setProperty("--radius", r + "px");
    cards.forEach((c, i) => { c.style.transform = `rotateY(${i * step}deg) translateZ(${r}px)`; });
  }
  function draw(now) {
    frame = 0;
    if (!alive || !visible) return;
    const dt = Math.min(50, now - before);
    before = now;
    if (!held && !root.matches(":hover, :focus-within")) goal -= dt * .006;
    angle += (goal - angle) * .09;
    ring.style.transform = `translateZ(calc(var(--radius) * -1)) rotateY(${angle}deg)`;
    const front = ((Math.round(-angle / step) % cards.length) + cards.length) % cards.length;
    cards.forEach((c, i) => {
      const facing = Math.cos((i * step + angle) * Math.PI / 180);
      c.style.setProperty("--shade", clamp(.82 - facing * .82));
      c.style.visibility = facing > -.15 ? "visible" : "hidden";
    });
    if (front !== current) { current = front; cards.forEach((c, i) => c.classList.toggle("front", i === front)); onChange(front); }
    wake();
  }
  function wake() { if (!frame && alive && visible) frame = requestAnimationFrame(draw); }
  const turn = by => { goal = (Math.round(goal / step) - by) * step; };
  const release = () => { if (held) { held = false; if (moved > 6) goal = Math.round(goal / step) * step; } };
  const area = root.querySelector(".ring-area");
  area.addEventListener("pointerdown", e => { held = true; moved = 0; startX = e.clientX; startGoal = goal; });
  area.addEventListener("pointermove", e => { if (held) { moved = Math.max(moved, Math.abs(e.clientX - startX)); goal = startGoal + (e.clientX - startX) * .28; } });
  addEventListener("pointerup", release);
  addEventListener("pointercancel", release);
  area.addEventListener("dragstart", e => e.preventDefault());
  area.addEventListener("click", e => { if (moved > 6) { e.preventDefault(); e.stopPropagation(); } }, true);
  root.querySelector("[data-turn='-1']").onclick = () => turn(-1);
  root.querySelector("[data-turn='1']").onclick = () => turn(1);
  cards.forEach((c, i) => c.addEventListener("focus", () => {
    if (!c.matches(":focus-visible")) return;
    const away = ((-i * step - goal) % 360 + 540) % 360 - 180;
    goal += away;
  }));
  const seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; before = performance.now(); wake(); });
  seen.observe(root);
  addEventListener("resize", size);
  size();
  return () => {
    alive = false;
    cancelAnimationFrame(frame);
    seen.disconnect();
    for (const [n, f] of [["pointerup", release], ["pointercancel", release], ["resize", size]]) removeEventListener(n, f);
  };
}

/* Pictures lean towards the pointer and catch the light. */
if (matchMedia("(hover: hover)").matches && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  let leaning = null;
  document.addEventListener("pointermove", e => {
    const el = e.target.closest?.(".card .tile, .product .frame, .know .frame");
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
