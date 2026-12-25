"use strict";
/* Your Colour Premiere: a short film and a poster made from one person's own colour result.
   Everything is drawn in this browser. The photo and the film are never sent anywhere. */
const TITLES = {
  "Light Spring": "First Light", "Warm Spring": "The Golden Hour", "Bright Spring": "Bright Young Thing", "Light Summer": "A Letter in Lavender",
  "Cool Summer": "The Rose Garden", "Soft Summer": "Mist over Udaipur", "Soft Autumn": "Sandalwood", "Warm Autumn": "The Spice Route",
  "Deep Autumn": "Amber at Midnight", "Deep Winter": "The Velvet Curtain", "Cool Winter": "Sapphire Nights", "Bright Winter": "Opening Night",
};
function startColourFilm(canvas, r, face, onEnd) {
  let pen = canvas.getContext("2d");
  const W = canvas.width = 720, H = canvas.height = 1080, shades = r.guide.best.slice(0, 6), title = TITLES[r.season] || r.season;
  const crest = new Image(), SCENE = 2.6, OPEN = 3, LENGTH = OPEN + shades.length * SCENE + 4, all = r.guide.best;
  const shade = document.createElement("canvas"); // the soft shadow behind the portrait, painted once
  shade.width = shade.height = 200;
  const ink = shade.getContext("2d"), blur = ink.createRadialGradient(100, 100, 66, 100, 100, 99);
  blur.addColorStop(0, "#000000b0");
  blur.addColorStop(1, "#00000000");
  ink.fillStyle = blur;
  ink.fillRect(0, 0, 200, 200);
  const ease = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
  let from = 0, frame = 0, alive = true, saving = null;
  const ready = Promise.all([new Promise(done => { crest.onload = crest.onerror = done; crest.src = "/static/img/crest.png"; }), document.fonts?.load("60px Cinzel"), document.fonts?.load("60px Playball")]).catch(() => {});

  const bright = hex => { const [a, b, c] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16)); return (.299 * a + .587 * b + .114 * c) / 255; };
  function text(words, y, size, {font = "Cinzel", colour = "#f7efe2", alpha = 1, wide = W - 110, spacing = 0} = {}) {
    pen.save();
    pen.globalAlpha *= alpha;
    pen.fillStyle = colour;
    pen.textAlign = "center";
    if ("letterSpacing" in pen) pen.letterSpacing = spacing + "px";
    do pen.font = `${size}px ${font}, serif`; while (pen.measureText(words).width > wide && --size > 12);
    pen.fillText(words, W / 2 + spacing / 2, y);
    pen.restore();
  }
  /* Satin: soft folds that sway a little. */
  function silk(hex, t) {
    pen.fillStyle = hex;
    pen.fillRect(0, 0, W, H);
    const folds = pen.createLinearGradient(0, 0, W, 0);
    for (let i = 0; i <= 24; i++) {
      const wave = Math.sin(i * 1.35 + t * .5) * .5 + Math.sin(i * .62 - t * .33) * .5;
      folds.addColorStop(i / 24, wave > 0 ? `rgba(255,255,255,${wave * .2})` : `rgba(8,2,14,${-wave * .42})`);
    }
    pen.fillStyle = folds;
    pen.fillRect(0, 0, W, H);
    const edge = pen.createRadialGradient(W / 2, H * .4, 180, W / 2, H * .45, 820);
    edge.addColorStop(0, "#0000");
    edge.addColorStop(1, "#080210c0");
    pen.fillStyle = edge;
    pen.fillRect(0, 0, W, H);
  }
  /* A record whose grooves are pressed in the person's own colours. */
  function record(x, y, size, turn) {
    pen.save();
    pen.translate(x, y);
    pen.rotate(turn);
    all.forEach((c, i) => {
      pen.beginPath();
      pen.arc(0, 0, size * (1 - i * .052), 0, 7);
      pen.fillStyle = c.hex;
      pen.fill();
      pen.strokeStyle = "#0003";
      pen.lineWidth = 2;
      pen.stroke();
    });
    if (pen.createConicGradient) {
      const shine = pen.createConicGradient(-turn - .6, 0, 0);
      [[0, "#fff0"], [.08, "#ffffff4d"], [.16, "#fff0"], [.5, "#fff0"], [.58, "#ffffff40"], [.66, "#fff0"], [1, "#fff0"]].forEach(([at, c]) => shine.addColorStop(at, c));
      pen.fillStyle = shine;
      pen.beginPath();
      pen.arc(0, 0, size, 0, 7);
      pen.fill();
    }
    pen.restore();
  }
  function portrait(x, y, wide, glow, strength) {
    const tall = face ? wide * face.height / face.width : wide * 1.25;
    pen.drawImage(shade, x - wide * .68, y + 18 - tall * .68, wide * 1.36, tall * 1.36);
    pen.save();
    pen.beginPath();
    pen.ellipse(x, y, wide / 2, tall / 2, 0, 0, 7);
    pen.clip();
    if (face) pen.drawImage(face, x - wide / 2, y - tall / 2, wide, tall);
    else { pen.fillStyle = r.skin_hex; pen.fillRect(x - wide / 2, y - tall / 2, wide, tall); }
    if (glow) {               // cloth reflects its own colour upwards onto the face
      const bounce = pen.createLinearGradient(0, y + tall / 2, 0, y - tall * .15);
      bounce.addColorStop(0, glow);
      bounce.addColorStop(1, glow + "00");
      pen.globalCompositeOperation = "soft-light";
      pen.globalAlpha = strength;
      pen.fillStyle = bounce;
      pen.fillRect(x - wide / 2, y - tall / 2, wide, tall);
    }
    pen.restore();
    pen.strokeStyle = "#e2b45a";
    for (const [gap, line] of [[7, 5], [18, 1.5]]) { pen.lineWidth = line; pen.beginPath(); pen.ellipse(x, y, wide / 2 + gap, tall / 2 + gap, 0, 0, 7); pen.stroke(); }
    return tall;
  }
  function confetti(t, alpha) {
    pen.save();
    for (let i = 0; i < 70; i++) {
      const u = (i * .6180339 + t * (.045 + .03 * (i % 5) / 5)) % 1, x = (i * 97.3 % W) + 26 * Math.sin(t + i), flip = Math.cos(t * 2.2 + i);
      pen.globalAlpha = alpha * (.45 + .5 * Math.abs(flip));
      pen.fillStyle = i % 4 ? "#e2b45a" : all[i % all.length].hex;
      pen.fillRect(x, u * (H + 40) - 20, 7, 3 + 7 * Math.abs(flip));
    }
    pen.restore();
  }
  function poster(t, show = 1) {
    pen.fillStyle = "#1b0f28";
    pen.fillRect(0, 0, W, H);
    const light = pen.createRadialGradient(W / 2, 400, 80, W / 2, 440, 700);
    light.addColorStop(0, "#5a3a7c");
    light.addColorStop(1, "#1b0f28");
    pen.fillStyle = light;
    pen.fillRect(0, 0, W, H);
    record(W / 2, 400, 292, t * .25);
    portrait(W / 2, 400, 250, all[0].hex, .3);
    confetti(t, .8);
    pen.strokeStyle = "#e2b45a";
    pen.lineWidth = 5;
    pen.strokeRect(24, 24, W - 48, H - 48);
    pen.lineWidth = 1.5;
    pen.strokeRect(37, 37, W - 74, H - 74);
    text("BELLEVOIX COUTURE PRESENTS", 86, 21, {colour: "#e2b45a", spacing: 4});
    text(title, 786, 74, {font: "Playball", colour: "#f3d58e", wide: W - 120, alpha: show});
    text(`A ${r.season} story`, 834, 27, {alpha: show});
    const width = 46, start = W / 2 - all.length * width / 2;
    all.forEach((c, i) => { pen.fillStyle = c.hex; pen.fillRect(start + i * width, 868, width + 1, 54); });
    text(`Starring you, in ${all.slice(0, 3).map(c => c.name.toLowerCase()).join(", ")}`, 962, 23, {font: "Figtree", alpha: show});
    if (crest.naturalWidth) pen.drawImage(crest, W / 2 - 23, 978, 46, 46 * crest.naturalHeight / crest.naturalWidth);
  }
  function draw(t) {
    pen.globalAlpha = 1;
    pen.globalCompositeOperation = "source-over";
    if (t < OPEN) {
      silk("#3e2557", t);
      const k = ease(t / 1.1) * (1 - ease((t - OPEN + .5) / .5));
      if (crest.naturalWidth) { pen.globalAlpha = k; pen.drawImage(crest, W / 2 - 70, 270, 140, 140 * crest.naturalHeight / crest.naturalWidth); pen.globalAlpha = 1; }
      text("BELLEVOIX COUTURE PRESENTS", 490, 23, {colour: "#e2b45a", alpha: k, spacing: 4});
      text(title, 590, 78, {font: "Playball", colour: "#f3d58e", alpha: ease((t - .5) / 1) * (1 - ease((t - OPEN + .5) / .5))});
      text("Starring you", 650, 28, {alpha: ease((t - 1) / .9) * (1 - ease((t - OPEN + .5) / .5))});
    } else if (t < LENGTH - 4) {
      const at = (t - OPEN) / SCENE, i = Math.floor(at), x = at - i, c = shades[i], last = i ? shades[i - 1].hex : "#3e2557", sweep = ease(x / .34);
      silk(last, t);
      pen.save();             // the next cloth is drawn across from the side, with a curved edge
      pen.beginPath();
      const edge = sweep * (W + 190), s = i % 2 ? -1 : 1, X = v => s > 0 ? v : W - v;
      pen.moveTo(X(-10), 0);
      pen.lineTo(X(edge - 190), 0);
      pen.quadraticCurveTo(X(edge + 60 * Math.sin(t * 2)), H / 2, X(edge - 120), H);
      pen.lineTo(X(-10), H);
      pen.clip();
      silk(c.hex, t);
      pen.restore();
      portrait(W / 2, 420, 392 + 10 * Math.sin(t * .6), sweep > .5 ? c.hex : last, .75);
      const shown = ease((x - .26) / .2) * (1 - ease((x - .9) / .1)), dark = bright(c.hex) > .62;
      text(c.name, 800, 62, {alpha: shown, colour: dark ? "#24123a" : "#f7efe2"});
      text(c.effect, 852, 42, {font: "Playball", alpha: shown, colour: dark ? "#5b2a1a" : "#f3d58e"});
    } else {
      poster(t, ease((t - LENGTH + 3.6) / 1.2));
      const fade = 1 - ease((t - LENGTH + 4) / .7);
      if (fade > 0) { pen.globalAlpha = fade; silk(shades[shades.length - 1].hex, t); pen.globalAlpha = 1; }
    }
    canvas.setAttribute("aria-label", t < LENGTH - 4 ? "Your colour film" : `Film poster: ${title}, a ${r.season} story, starring you`);
  }
  function tick(now) {
    if (!alive) return;
    if (!from) from = now;
    const t = Math.min(LENGTH, (now - from) / 1000);
    draw(t);
    if (t < LENGTH) { frame = requestAnimationFrame(tick); return; }
    frame = 0;
    if (saving) { saving.stop(); saving = null; }
    onEnd();
  }
  const give = (blob, name) => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  };
  /* A hidden rehearsal: the browser prepares each effect once, off-screen, so the film itself doesn't pause. */
  let rehearsed = null;
  const rehearse = () => rehearsed ||= (async () => {
    await ready;
    const wings = document.createElement("canvas"), backstage = wings.getContext("2d"), stage = pen, label = canvas.getAttribute("aria-label");
    wings.width = W;
    wings.height = H;
    for (const t of [1.2, OPEN + .3, OPEN + 1.4, LENGTH - 3.7, LENGTH]) {
      if (!alive) return;
      pen = backstage;
      try { draw(t); } finally { pen = stage; if (label) canvas.setAttribute("aria-label", label); }
      (await createImageBitmap(wings)).close();
      await new Promise(requestAnimationFrame);
    }
  })().catch(() => {});
  const film = {
    async play() { await rehearse(); if (!alive) return; cancelAnimationFrame(frame); from = 0; frame = requestAnimationFrame(tick); },
    async poster() { await ready; if (!alive) return; cancelAnimationFrame(frame); frame = 0; if (saving) { saving.onstop = null; saving.stop(); saving = null; } draw(LENGTH); onEnd(); },
    async savePoster() { await film.poster(); canvas.toBlob(b => b && give(b, "my-colour-premiere.png"), "image/png"); },
    canSave: !!(canvas.captureStream && window.MediaRecorder),
    saveFilm() {
      const kind = ["video/mp4", "video/webm;codecs=vp9", "video/webm"].find(k => MediaRecorder.isTypeSupported(k)), parts = [];
      cancelAnimationFrame(frame);
      draw(0);
      saving = new MediaRecorder(canvas.captureStream(30), {mimeType: kind, videoBitsPerSecond: 6e6});
      saving.ondataavailable = e => e.data.size && parts.push(e.data);
      saving.onstop = () => give(new Blob(parts, {type: kind}), "my-colour-premiere." + (kind.includes("mp4") ? "mp4" : "webm"));
      saving.start();
      return film.play();
    },
    stop() { alive = false; cancelAnimationFrame(frame); if (saving) { saving.onstop = null; saving.stop(); } },
  };
  return film;
}
