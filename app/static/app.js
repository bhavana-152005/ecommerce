"use strict";
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const money = n => new Intl.NumberFormat("en-IN", {style: "currency", currency: "INR", maximumFractionDigits: 0}).format(n);
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const main = $("#main");
const state = {user: null, products: [], ai: false, season: null};
if (!still) document.documentElement.classList.add("js");

async function api(path, options = {}) {
  const {json, ...rest} = options;
  if (json) Object.assign(rest, {body: JSON.stringify(json), headers: {"Content-Type": "application/json"}});
  let r;
  try { r = await fetch("/api" + path, rest); }
  catch { throw new Error("The connection was lost. Please check your internet and try again."); }
  const data = r.status === 204 ? null : await r.json().catch(() => null);
  if (r.ok) return data;
  const d = data?.detail;
  const names = {pincode: "PIN code", recipient: "full name"};
  throw Object.assign(new Error(Array.isArray(d)
    ? `Please check the ${names[d[0].loc.at(-1)] || d[0].loc.at(-1)} and try again.`
    : d || "Something went wrong. Please try again."), {status: r.status});
}

let toastTimer;
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").classList.add("on");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("on"), 3200);
}
function showBag(count) {
  const badge = $("#bag-count");
  if (+badge.textContent !== count && count) { badge.classList.remove("pop"); void badge.offsetWidth; badge.classList.add("pop"); }
  badge.textContent = count;
  badge.classList.toggle("none", !count);
  $("#bag-link").setAttribute("aria-label", `Your bag, ${count} ${count === 1 ? "item" : "items"}`);
}
function showUser() { $("#who").textContent = state.user ? state.user.name.split(" ")[0] : "Sign in"; }
function showWishes() {
  const n = board.all().filter(find).length;
  $("#wish-count").textContent = n;
  $("#wish-count").classList.toggle("none", !n);
  $("#wish-link").setAttribute("aria-label", `Your wish list, ${n} ${n === 1 ? "piece" : "pieces"}`);
}

/* ---------- pieces ---------- */
const card = p => `<a class="card reveal" href="/piece/${p.id}"><div class="tile"><img src="${p.image}" alt="${esc(p.name)}" loading="lazy"></div>
  <b>${esc(p.name)}</b><span class="quiet">${p.in_stock ? money(p.price) : "Sold out"}</span></a>`;
/* The board: every piece is a pin with its own shape. Pieces from the Stardust 2000 edit turn as they come into view. */
  const y2k = p => p.image.includes("/y2k/"), pose = p => p.image.split("/").pop().replace(".jpg", "");
  const SHAPE = {tiered: 1.4, anarkali: 1.4, anarkali2: 1.4, parachute2: 1.4, tee2: 1, bomber2: 1, pleat2: 1, heartbag: 1, moonbag: 1, moonbag2: 1, hoops: 1, hairbow: 1, tiara: .8, gown: 1.4, gown2: 1.4, slip: 1.4, slip2: 1.4, lehenga: 1.4, lehenga2: 1.4, maxi: 1.4, maxi2: 1.4, parachute: 1.4, tee: 1, bomber: 1, pleat: 1, bag: 1, bag2: 1, choker: 1, rings: 1, shades: .8, shades2: .8};
  const shape = p => face(p) !== p.image ? 1.4 : y2k(p) ? SHAPE[pose(p)] || 1.25 : [1.33, 1.5, 1.33, 1.2][p.name.length % 4];
  const TURNS = new Set(["bag", "shades", "clips", "choker", "heartlace", "rings", "gown", "slip2", "bubble", "tee", "lehenga", "bomber", "anarkali", "tiara", "disco", "hoops", "heartbag", "hairbow"]);
/* Regular photographs that also have a Stardust studio backdrop (training/studio.py). Only the background is changed. */
const STUDIO = new Set(["amethyst-off-shoulder-gown", "aurum-column-gown", "burgundy-starlight-gown", "coral-silk-saree", "coral-top-handle-bag", "crimson-bridal-lehenga", "fan-motif-skirt-set", "filigree-bangle-set", "gilded-bloom-gown", "gilded-marquee-gown", "ivory-satin-gown", "ivory-tailored-blazer", "layered-medallion-necklace", "midnight-spotlight-gown", "midnight-train-gown", "millennium-silver-gown", "mist-embroidered-anarkali", "moonlit-sequin-gown", "mulberry-embroidered-anarkali", "nineties-satin-gown", "nocturne-slit-gown", "peacock-saree", "rani-noir-lehenga", "ruby-siren-gown", "sapphire-halo-earrings", "scarlet-chiffon-gown", "seville-mermaid-gown", "sindoor-red-anarkali"]);
const face = p => STUDIO.has(p.id) && p.image === `/static/img/${p.id}.jpg` ? `/static/img/studio/${p.id}.jpg` : p.image; // a new photo from the owner always wins
  const turn = p => y2k(p) && !still && TURNS.has(pose(p)) ? ` data-turn="/static/img/y2k/${pose(p)}.webp"` : "";
  const board = {all: () => { try { return JSON.parse(localStorage.board || "[]"); } catch { return []; } },
    has: id => board.all().includes(id),
    flip: id => { const b = board.all(), on = !b.includes(id); try { localStorage.board = JSON.stringify(on ? [...b, id] : b.filter(x => x !== id)); } catch {} return on; }};
  const pin = p => `<article class="pin reveal"><a href="/piece/${p.id}"><div class="pic" style="aspect-ratio:1/${shape(p)}"><img src="${face(p)}" alt="${esc(p.name)}" loading="lazy"${turn(p)}></div>
    <b>${esc(p.name)}</b><span>${p.in_stock ? money(p.price) : "Sold out"}</span></a>
    <button class="save" data-save="${p.id}" aria-pressed="${board.has(p.id)}" aria-label="Keep ${esc(p.name)} on my wish list"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5C5 15.4 3 12 3 8.800A4.800 4.800 0 0 1 12 6.500 4.800 4.800 0 0 1 21 8.800C21 12 19 15.400 12 20.500Z"/></svg></button></article>`;
const PRICES = {"5": [0, 5000, "Under ₹5,000"], "15": [5000, 15000, "₹5,000 to ₹15,000"], "40": [15000, 40000, "₹15,000 to ₹40,000"], "70": [40000, 70000, "₹40,000 to ₹70,000"], "more": [70000, Infinity, "₹70,000 and above"]};
const SHADES = {Black: ["Black"], "White and ivory": ["White", "Ivory", "Pearl", "Champagne"], Pink: ["Pink", "Coral"], Red: ["Red", "Burgundy"], Purple: ["Purple", "Plum", "Aubergine", "Lavender"],
  Blue: ["Blue", "Sapphire", "Teal", "Navy"], Green: ["Green", "Emerald", "Mint"], "Gold and yellow": ["Gold", "Yellow"], Silver: ["Silver", "Grey"]};
/* Lays pieces out like pins on a board, each in the shortest column. */
function layPins(list, empty, after) {
  const grid = $("#grid"), wide = () => Math.max(2, Math.min(5, Math.floor(grid.clientWidth / 250)));
  const put = () => {
    grid.dataset.cols = wide();
    const piles = Array.from({length: wide()}, () => ({tall: 0, html: ""}));
    list.forEach(p => { const c = piles.reduce((a, b) => b.tall < a.tall - .01 ? b : a); c.html += pin(p); c.tall += shape(p) + .3; });
    grid.innerHTML = list.length ? piles.map(c => `<div>${c.html}</div>`).join("") : `<p class="lede">${empty}</p>`;
    keepers(grid, after);
    spin(grid);
    reveal();
  };
  put();
  if (layPins.fit) removeEventListener("resize", layPins.fit);
  layPins.fit = () => { if (grid.isConnected && +grid.dataset.cols !== wide()) put(); };
  addEventListener("resize", layPins.fit);
}
let spinner;
  function spin(root) {
    spinner?.disconnect();
    spinner = new IntersectionObserver(es => es.forEach(e => {
      const img = e.target, flat = img.dataset.flat ??= img.getAttribute("src");
      if (!e.isIntersecting) { img.src = flat; return; }
      const next = new Image(); next.onload = () => { if (img.isConnected) img.src = next.src; }; next.src = img.dataset.turn;
    }), {threshold: .6});
    $$("[data-turn]", root).forEach(i => spinner.observe(i));
  }
  function keepers(root, after) {
    $$("[data-save]", root).forEach(b => b.onclick = () => { b.setAttribute("aria-pressed", board.flip(b.dataset.save)); showWishes(); after?.(); });
  }
  const find = id => state.products.find(p => p.id === id);
const tile = id => { const p = find(id); return p ? `<a class="tile" href="/piece/${id}"><img src="${p.image}" alt="" loading="lazy"><span>${esc(p.name)}</span></a>` : ""; };
const deco = `<div class="deco reveal"><i></i></div>`;
/* The opening scenes: words, then the portrait that goes with them. */
const SCENES = [
  ["ivory-satin-gown", "One line of white satin", "The 1990s knew it first: when the cut is right, nothing else is needed."],
  ["mulberry-embroidered-anarkali", "A garden, sewn by hand", "Thread and gold work climbing from the hem, the way Indian ateliers have always told stories."],
  ["millennium-silver-gown", "The year 2000, grown up", "Liquid silver from the turn of the millennium, with all of the shine and none of the noise."],
];
/* The dressing room. ratio is width / height of the picture; centre is where the figure stands across it. */
const LOOKS = [["ivory-satin-gown", .374, .449], ["mulberry-embroidered-anarkali", .512, .433], ["emerald-column-gown", .316, .585], ["crimson-bridal-lehenga", .528, .494],
  ["gilded-bloom-gown", .784, .49], ["coral-silk-saree", .428, .469], ["millennium-silver-gown", .451, .402], ["sindoor-red-anarkali", .384, .441], ["aurum-column-gown", .628, .502],
  ["peacock-saree", .318, .429], ["burgundy-starlight-gown", .642, .368], ["nocturne-slit-gown", .255, .595], ["scarlet-chiffon-gown", .813, .647], ["seville-mermaid-gown", .853, .527],
].map(([id, ratio, centre]) => ({id, ratio, centre}));
const cut = id => `/static/img/looks/${id}.webp`;
let stops = [];
const FAN = ["#5b1228", "#c4122f", "#cf9420", "#0b6b4f", "#12707a", "#1d3f86", "#5a1550", "#b9a5dc"];

const pages = {
  home() {
    const scenes = SCENES.filter(([id]) => find(id)), looks = LOOKS.filter(l => find(l.id));
    const glam = ["silver-screen-gown", "gilded-marquee-gown", "emerald-column-gown", "violet-premiere-gown", "burgundy-starlight-gown"].map(find).filter(Boolean);
    const seen = sessionStorage.seen, small = innerWidth <= 820 ? "-phone" : ""; // phones get a smaller cut of the film
    try { sessionStorage.seen = "1"; } catch {}
    main.innerHTML = `
    <section class="premiere${still ? " calm" : ""}" style="--n:${scenes.length + 2}" aria-label="The Bellevoix show"><div class="stage">
      <article class="scene first"><figure class="shot atelier" style="--still:url(/static/img/atelier${small}.jpg)"><video id="atelier" muted loop playsinline preload="auto" poster="/static/img/atelier${small}.jpg"${still ? "" : ` src="/static/atelier${small}.mp4"`} aria-label="An animated Bellevoix muse on a gold and aubergine stage. Outfits circle around her, and she changes from one into the next."></video></figure><div class="words"><h1>${esc(document.documentElement.dataset.headline)}</h1>
        <p class="lede">${esc(document.documentElement.dataset.tagline)}</p>
        <div class="row"><a class="gold" href="/shop"><span>Explore <span class="long">the </span>collection</span></a><a class="line" href="/colours">Find your colours</a></div></div></article>
      <article class="scene"><div class="words"><h2>Where it all began</h2><p class="lede">Black couture and antique gold: the picture this house was built around.</p><p><a class="line" href="/about">Read our story</a></p></div>
        <figure class="shot film"><video id="film" muted playsinline preload="auto" poster="/static/img/film-${still ? "last" : "first"}.jpg"><source src="/static/film.mp4" type="video/mp4"></video></figure></article>
      ${scenes.map(([id, title, text]) => `<article class="scene"><div class="words"><h2>${title}</h2><p class="lede">${text}</p><p><a class="line" href="/piece/${id}">${esc(find(id).name)}</a></p></div>
        <figure class="shot"><img src="${find(id).image}" alt="${esc(find(id).name)}"></figure></article>`).join("")}
      ${still || seen ? "" : `<div class="title-card" aria-hidden="true"><i class="logo"></i></div>`}
    </div></section>
    ${looks.length > 4 ? `<section class="salon" id="salon" aria-labelledby="salon-title">
      <div class="salon-head"><h2 class="script" id="salon-title">The dressing room</h2><p class="lede">From the red carpet to the mandap. Turn the stage and choose your entrance.</p></div>
      <div class="room" role="group" aria-label="Looks to see. Use the arrow buttons to change the look.">
        ${looks.map(l => `<button class="figure" aria-label="Show the ${esc(find(l.id).name)}"><img data-src="${cut(l.id)}" alt="" draggable="false"></button>`).join("")}
      </div>
      <div class="salon-foot"><button class="arrow" data-step="-1" aria-label="Previous look"></button><div class="salon-name" aria-live="polite"></div><button class="arrow next" data-step="1" aria-label="Next look"></button></div>
      <button class="text hold" aria-pressed="false">Pause</button>
    </section>` : ""}
    <section class="stardust" aria-labelledby="stardust-title"><div class="stardust-head"><h2 class="script" id="stardust-title">Stardust 2000</h2><p>Bubble skirts, baby tees and chrome hearts. Every piece is our own design.</p><a class="line" href="/shop?type=Stardust%202000">See the edit</a></div>
      <div class="strip" tabindex="0" role="group" aria-label="Pieces from Stardust 2000">${["bubblegum-bubble-dress", "heart-eyes-shades", "disco-star-lehenga", "disco-pixel-bag", "black-cherry-slip-dress", "candy-chrome-rings", "strawberry-bomber", "liquid-heart-necklace", "lilac-daydream-gown"].map(find).filter(Boolean).map(pin).join("")}</div>
    </section>
    <section class="band paper"><div class="paper-grid">
      <div class="draft reveal" style="--cut:50%"><img class="ink" src="${cut("sketch")}" alt="Pencil drawing of the Mulberry Embroidered Anarkali" loading="lazy"><img class="silk" src="${cut("mulberry-embroidered-anarkali")}" alt="The finished anarkali" loading="lazy"><i aria-hidden="true"></i>
        <input type="range" min="0" max="100" value="50" aria-label="Slide from the drawing to the finished piece"></div>
      <div class="know-text"><h2 class="script reveal">Get to know us</h2>
        <p class="lede reveal">At Bellevoix Couture, we celebrate the essence of elegance in today’s modern world where luxury meets minimalism. Our creations are designed for those who embrace understated sophistication, blending the latest global trends with timeless craftsmanship.</p>
        <p class="lede reveal">We reimagine Indian artistry, infusing rich textiles seamlessly into contemporary Western couture.</p>
        <p class="reveal"><a class="line" href="/about">Read our story</a></p></div></div>
    </section>
    <section class="band worlds" aria-label="Western and Indian couture">
      <a class="world reveal" href="/shop?type=Hollywood%20Glam"><img src="${find("emerald-column-gown")?.image}" alt="" loading="lazy"><b>Hollywood nights</b><span>Satin, sequins and a slow walk down the stairs</span></a>
      <a class="world reveal" href="/shop?type=Indian%20Couture"><img src="${find("coral-silk-saree")?.image}" alt="" loading="lazy"><b>Indian evenings</b><span>Silk, zari and lamplight</span></a>
    </section>
    <section class="band colours">
      <div class="fan reveal" aria-hidden="true">${FAN.map((c, i) => `<i style="--c:${c};--r:${(i - 3.5) * 13}deg"></i>`).join("")}</div>
      <div class="stack reveal"><h2>Wear the colours that love you back</h2>
        <p class="lede">Share one daylight photo. We’ll read your undertone, depth and contrast, then show your palette and the pieces that belong in it. Your photo is never saved.</p>
        <a class="gold" href="/colours">Find your colours</a></div>
    </section>
    <section class="glam">${still ? "" : `<canvas class="flutter" aria-hidden="true"></canvas>`}
      <h2 class="script reveal">The finale</h2><p class="lede reveal">Every show ends on the staircase. Our love letter to the couture finales of the 1990s.</p>
      <div class="stairs reveal">${glam.map((p, i) => `<a href="/piece/${p.id}" style="--n:${i}"><img src="${p.image}" alt="" loading="lazy"><span><b>${esc(p.name)}</b>${money(p.price)}</span></a>`).join("")}</div>
      <a class="gold" href="/shop?type=Hollywood%20Glam">See the glam edit</a>
    </section>
    <section class="band"><h2 class="reveal" style="margin-bottom:36px">For the evening ahead</h2>
      <div class="grid">${["nocturne-slit-gown", "crimson-bridal-lehenga", "peacock-saree", "marigold-skirt-set", "scarlet-chiffon-gown", "sapphire-halo-earrings", "ivory-tailored-blazer", "filigree-bangle-set"].map(find).filter(Boolean).map(card).join("")}</div>
      <p style="margin-top:40px"><a class="line" href="/shop">See every piece</a></p></section>`;
    if (looks.length > 4) stops.push(startSalon($(".salon"), looks, still, i => {
      const p = find(looks[i].id);
      $(".salon-name").innerHTML = `<b>${esc(p.name)}</b><span>${p.in_stock ? money(p.price) : "Sold out"}</span><a class="text" href="/piece/${p.id}">See this look</a>`;
    }));
    $(".draft input").oninput = e => $(".draft").style.setProperty("--cut", e.target.value + "%");
    if (still) return;
    stops.push(startFlutter($(".flutter")), startPremiere($(".premiere")));
  },

  shop() {
    document.title = "Collection | Bellevoix Couture";
    const EDIT = "Stardust 2000", ask = new URLSearchParams(location.search), kinds = ["All", EDIT, ...new Set(state.products.map(p => p.category))];
    const seen = key => new Set(state.products.flatMap(key)), sizes = seen(p => p.sizes), days = [...seen(p => p.occasions)].sort();
    const FILTERS = {
      sort: ["Sort by", [["low", "Price: low to high"], ["high", "Price: high to low"], ["new", "Stardust first"], ["name", "Name: A to Z"]], "Featured"],
      price: ["Price", Object.keys(PRICES).map(k => [k, PRICES[k][2]]), "Any price"],
      colour: ["Colour", Object.keys(SHADES).filter(k => state.products.some(p => SHADES[k].includes(p.colour))).map(k => [k, k]), "Any colour"],
      occasion: ["Occasion", days.map(d => [d, d[0].toUpperCase() + d.slice(1)]), "Any occasion"],
      size: ["Size", [..."XS S M L XL".split(" ").filter(s => sizes.has(s)), ...[...sizes].filter(s => !/^X?[SML]L?$|^XL$/.test(s))].map(s => [s, s]), "Any size"],
    };
    const set = {type: kinds.includes(ask.get("type")) ? ask.get("type") : "All"};
    for (const [key, [, options]] of Object.entries(FILTERS)) set[key] = options.some(([v]) => v === ask.get(key)) ? ask.get(key) : "";
    main.innerHTML = `<section class="band page shop"><h1>The collection</h1>
      <div class="filters" role="group" aria-label="Kind of piece">${kinds.map(k => `<button data-kind="${esc(k)}">${esc(k)}</button>`).join("")}</div>
      <div class="refine">${Object.entries(FILTERS).map(([key, [label, options, any]]) => `<label>${label}<select data-filter="${key}"><option value="">${any}</option>${options.map(([v, words]) => `<option value="${esc(v)}">${esc(words)}</option>`).join("")}</select></label>`).join("")}</div>
      <p class="found"><span id="found" role="status"></span> <button class="text" id="clear">Clear filters</button></p>
      <div class="pins" id="grid"></div></section>`;
    const bits = state.products.filter(p => y2k(p) && p.category === "Accessories"), worn = state.products.filter(p => y2k(p) && p.category !== "Accessories");
    const even = worn.filter((p, i) => i % 2 === 0), odd = worn.filter((p, i) => i % 2), order = [...even, ...odd]; // two colours of one design don't sit together
    const fresh = [], own = p => p.image.startsWith("/photos/"), classic = state.products.filter(p => !y2k(p) && !own(p)), mixed = state.products.filter(own); // the owner's own additions come first
    order.forEach((p, i) => { fresh.push(p); if (i % 2) fresh.push(...bits.splice(0, 1)); }); fresh.push(...bits);
    while (fresh.length || classic.length) mixed.push(...fresh.splice(0, 2), ...classic.splice(0, 2)); // new and classic side by side
    const SORTS = {low: (a, b) => a.price - b.price, high: (a, b) => b.price - a.price, new: (a, b) => y2k(b) - y2k(a), name: (a, b) => a.name.localeCompare(b.name)};
    const draw = () => {
      const [from, to] = PRICES[set.price] || [0, Infinity];
      const list = mixed.filter(p => (set.type === "All" || (set.type === EDIT ? y2k(p) : p.category === set.type)) && p.price >= from && p.price < to
        && (!set.colour || SHADES[set.colour].includes(p.colour)) && (!set.occasion || p.occasions.includes(set.occasion)) && (!set.size || p.sizes.includes(set.size)));
      if (set.sort) list.sort(SORTS[set.sort]);
      layPins(list, "Nothing matches all of these. Clear a filter, or ask Sol to help.");
      $("#found").textContent = `${list.length} ${list.length === 1 ? "piece" : "pieces"}`;
      $("#clear").hidden = set.type === "All" && !Object.keys(FILTERS).some(key => set[key]);
      $$("[data-kind]").forEach(b => b.setAttribute("aria-pressed", b.dataset.kind === set.type));
      $$("[data-filter]").forEach(s => { s.value = set[s.dataset.filter]; s.classList.toggle("on", !!s.value); });
      const query = new URLSearchParams(Object.entries(set).filter(([, v]) => v && v !== "All")).toString();
      history.replaceState(history.state, "", "/shop" + (query ? "?" + query : ""));
    };
    $$("[data-kind]").forEach(b => b.onclick = () => { set.type = b.dataset.kind; draw(); });
    $$("[data-filter]").forEach(s => s.onchange = () => { set[s.dataset.filter] = s.value; draw(); });
    $("#clear").onclick = () => { Object.keys(set).forEach(key => set[key] = key === "type" ? "All" : ""); draw(); };
    draw();
  },

  wishlist() {
    document.title = "Your wish list | Bellevoix Couture";
    main.innerHTML = `<section class="band page shop"><h1>Your wish list</h1><p class="found" id="found"></p><div class="pins" id="grid"></div></section>`;
    const draw = () => {
      const list = board.all().map(find).filter(Boolean).reverse();
      layPins(list, "Nothing here yet. Tap the heart on any piece and it will wait for you here.", draw);
      $("#found").innerHTML = list.length ? "Saved in this browser only." : `<a class="gold" href="/shop">See the collection</a>`;
    };
    draw();
  },

  piece(id) {
    const p = find(id);
    if (!p) return pages.missing();
    document.title = p.name + " | Bellevoix Couture";
    const like = state.products.filter(o => o.id !== id && o.occasions.some(x => p.occasions.includes(x)))
      .sort((a, b) => (a.category !== "Accessories") - (b.category !== "Accessories")).slice(0, 4);
    const only = p.sizes.length === 1;
    main.innerHTML = `<section class="band page"><div class="product">
      <div><div class="frame"><img id="photo" src="${face(p)}" alt="${esc(p.name)}"${turn(p)}></div>${face(p) !== p.image && id !== "coral-top-handle-bag" ? `<div class="views" role="group" aria-label="Photo"><button data-view="${face(p)}" aria-pressed="true">Stardust studio</button><button data-view="${p.image}" aria-pressed="false">Original photo</button></div>` : ""}</div>
      <form class="stack" id="add"><h1>${esc(p.name)}</h1><p class="price">${money(p.price)}</p><p class="lede">${esc(p.description)}</p>
        <p><span class="dot" style="--c:${p.hex}"></span>${esc(p.colour)}</p>
        <fieldset class="sizes"><legend>Size</legend>${p.sizes.map(s => `<label><input type="radio" name="size" value="${esc(s)}" ${only ? "checked" : ""} required><span>${esc(s)}</span></label>`).join("")}</fieldset>
        <div class="row"><button class="gold" ${p.in_stock ? "" : "disabled"}>${p.in_stock ? "Add to bag" : "Sold out"}</button>
        <button type="button" class="line" id="ask">Ask Sol about this</button></div><p class="error" role="alert"></p></form></div></section>
      <section class="band" style="padding-top:0"><h2 style="margin-bottom:30px">Lovely together</h2><div class="grid">${like.map(card).join("")}</div></section>`;
    $$("[data-view]").forEach(b => b.onclick = () => { $("#photo").src = b.dataset.view; $$("[data-view]").forEach(o => o.setAttribute("aria-pressed", o === b)); });
    $("#ask").onclick = () => { openSol(); say(`How would you style the ${p.name}?`); };
    $("#add").onsubmit = async e => {
      e.preventDefault();
      const button = $("#add .gold");
      button.disabled = true;
      $("#add .error").textContent = "";
      try {
        openCart(await api("/bag", {method: "POST", json: {product_id: id, size: new FormData(e.target).get("size")}}), true);
      } catch (err) { $("#add .error").textContent = err.message; }
      button.disabled = false;
    };
  },

  async bag() {
    document.title = "Your bag | Bellevoix Couture";
    drawBag(await api("/bag"));
  },

  async checkout() {
    document.title = "Checkout | Bellevoix Couture";
    if (!state.user) return go("/account?next=/checkout", true);
    const bag = await api("/bag");
    if (!bag.count) return go("/bag", true);
    const field = (name, label, attrs = "") => `<label for="${name}">${label}<input id="${name}" name="${name}" ${attrs}></label>`;
    const steps = ["Your details", "Delivery", "Review"];
    main.innerHTML = `<section class="band page"><h1>Checkout</h1>
      <ol class="steps">${steps.map((s, i) => `<li><button type="button" data-step="${i}">${s}</button></li>`).join("")}</ol>
      <div class="split"><form class="fields" id="order" novalidate>
      <fieldset data-panel><legend>Your details</legend>
        ${field("recipient", "Full name", `required autocomplete="name" minlength="2" maxlength="80" value="${esc(state.user.name)}"`)}
        ${field("phone", "Mobile number", 'required autocomplete="tel" inputmode="tel" pattern="\\+?[0-9][0-9 \\-]{8,16}" title="Please enter a phone number with at least 9 digits."')}
        <p class="quiet">Your order confirmation goes to <b>${esc(state.user.email)}</b>.</p></fieldset>
      <fieldset data-panel><legend>Delivery address</legend>
        ${field("address", "House number, building and street", 'required autocomplete="street-address" minlength="10" maxlength="220"')}
        ${field("landmark", "Landmark (optional)", 'maxlength="80"')}
        <div class="two">${field("city", "City", 'required autocomplete="address-level2" minlength="2" maxlength="60"')}
        ${field("state", "State", 'required autocomplete="address-level1" minlength="2" maxlength="60" list="states"')}
        ${field("pincode", "PIN code", 'required autocomplete="postal-code" inputmode="numeric" pattern="[1-9][0-9]{5}" title="Please enter a six-digit PIN code."')}</div>
        <datalist id="states">${STATES.map(s => `<option>${s}</option>`).join("")}</datalist>
        <div class="choices" role="radiogroup" aria-label="Delivery speed">
          <label><input type="radio" name="delivery" value="standard" checked><span><b>Standard</b>5 to 7 days<em>Free</em></span></label>
          <label><input type="radio" name="delivery" value="express"><span><b>Express</b>2 days<em>${money(499)}</em></span></label></div>
        <p class="quiet">This is a demonstration shop, so you can use a made-up address.</p></fieldset>
      <fieldset data-panel><legend>Review your order</legend><div id="review"></div>
        <p><b>Payment:</b> none. This is a portfolio demonstration, so no payment is taken and nothing is shipped.</p></fieldset>
      <p class="error" role="alert"></p><div class="row"><button class="gold" id="next"></button><button type="button" class="text" id="back">Back</button></div></form>
      <aside class="panel"><h3>Your bag</h3>${bag.items.map(i => `<div class="mini"><img src="${i.product.image}" alt=""><span>${esc(i.product.name)}<br><span class="quiet">${esc(i.size)} × ${i.quantity}</span></span><span>${money(i.line_total)}</span></div>`).join("")}
        <div class="sum"><span>Delivery</span><span id="fee"></span></div><div class="sum"><b>Total</b><b id="total"></b></div><a class="text" href="/bag">Edit bag</a></aside></div></section>`;
    const form = $("#order"), panels = $$("[data-panel]"), error = $("#order .error");
    let at = 0;
    const totals = () => {
      const fee = form.delivery.value === "express" ? 499 : 0;
      $("#fee").textContent = fee ? money(fee) : "Free";
      $("#total").textContent = money(bag.total + fee);
    };
    const show = n => {
      at = n;
      error.textContent = "";
      panels.forEach((p, i) => p.hidden = i !== n);
      $$("[data-step]").forEach((b, i) => { b.disabled = i > n; i === n ? b.setAttribute("aria-current", "step") : b.removeAttribute("aria-current"); });
      $("#next").textContent = n === 2 ? "Place demo order" : "Continue";
      $("#back").hidden = n === 0;
      if (n === 2) {
        const v = Object.fromEntries(new FormData(form));
        $("#review").innerHTML = `<p>${esc(v.recipient)}, ${esc(v.phone)}<br>${esc([v.address, v.landmark, v.city, `${v.state} ${v.pincode}`].filter(Boolean).join(", "))}<br>${v.delivery === "express" ? "Express delivery, 2 days" : "Standard delivery, 5 to 7 days"}</p>`;
      }
      totals();
    };
    $$("[data-step]").forEach((b, i) => b.onclick = () => show(i));
    $("#back").onclick = () => show(at - 1);
    form.onchange = totals;
    form.onsubmit = async e => {
      e.preventDefault();
      const wrong = $$("input", panels[at]).find(i => !i.checkValidity());
      if (wrong) return wrong.reportValidity();
      if (at < 2) { show(at + 1); scrollTo({top: 0, behavior: still ? "auto" : "smooth"}); return; }
      const button = $("#next");
      button.disabled = true;
      button.textContent = "Placing your order";
      try {
        const order = await api("/orders", {method: "POST", json: Object.fromEntries(new FormData(form))});
        state.emailed = order.email_sent ? order.id : null;
        showBag(0);
        api("/products").then(p => { state.products = p; }).catch(() => {});
        await go("/thanks/" + order.id, true);
      } catch (err) { error.textContent = err.message; button.disabled = false; button.textContent = "Place demo order"; }
    };
    show(0);
  },

  async thanks(id) {
    document.title = "Thank you | Bellevoix Couture";
    if (!state.user) return go("/account", true);
    const order = (await api("/orders")).find(o => o.id === id);
    if (!order) return pages.missing();
    main.innerHTML = `<section class="band page thanks"><i class="logo"></i><h1 class="script">Thank you for shopping with us</h1>
      <p class="lede">${esc(order.recipient.split(" ")[0])}, your order <b>${esc(order.id)}</b> is confirmed.</p>
      ${state.emailed === id ? `<p>We’ve sent the details to <b>${esc(state.user.email)}</b>. If you can’t see it, please check spam.</p>` : ""}
      <div class="panel">${order.items.map(i => `<div class="sum"><span>${esc(i.name)}, ${esc(i.size)} × ${i.quantity}</span><span>${money(i.unit_price * i.quantity)}</span></div>`).join("")}
        <div class="sum"><span>${order.delivery === "express" ? "Express" : "Standard"} delivery</span><span>${order.delivery_fee ? money(order.delivery_fee) : "Free"}</span></div>
        <div class="sum"><b>Total</b><b>${money(order.total)}</b></div><p class="quiet">To ${esc(order.recipient)}, ${esc(order.address)}</p></div>
      <p class="quiet">This is a portfolio demonstration: no payment was taken and nothing will be shipped.</p>
      <div class="row"><a class="gold" href="/shop">Keep exploring</a><a class="line" href="/account">See your orders</a></div></section>`;
  },

  async account() {
    document.title = "Your account | Bellevoix Couture";
    if (!state.user) return signIn();
    const orders = await api("/orders");
    main.innerHTML = `<section class="band page"><h1>Hello, ${esc(state.user.name.split(" ")[0])}</h1><p class="quiet" style="margin:14px 0 40px">${esc(state.user.email)} <button class="text" id="out" style="margin-left:12px">Sign out</button></p>
      <h2 style="margin-bottom:20px">Your orders</h2>${orders.length ? orders.map(o => `<div class="panel" style="margin-bottom:18px"><div class="sum"><h3>${esc(o.id)}</h3><b>${esc(o.status)}</b></div>
        <p>${o.items.map(i => `${esc(i.name)}, ${esc(i.size)} × ${i.quantity}`).join("<br>")}</p>
        <div class="sum"><span>${new Date(o.created_at).toLocaleDateString("en-IN", {dateStyle: "long"})}</span><span>${money(o.total)}</span></div>
        ${o.status === "Confirmed" ? `<button class="text" style="justify-self:start" data-cancel="${esc(o.id)}">Cancel order</button>` : ""}</div>`).join("")
        : `<p class="lede" style="margin-bottom:24px">No orders yet.</p><a class="gold" href="/shop">Explore the collection</a>`}</section>`;
    $("#out").onclick = async () => { await api("/logout", {method: "POST"}); state.user = null; showUser(); showBag(0); go("/"); };
    $$("[data-cancel]").forEach(b => b.onclick = async () => {
      if (b.dataset.sure !== "1") { b.dataset.sure = 1; b.textContent = "Press again to cancel this order"; return; }
      try { await api(`/orders/${b.dataset.cancel}/cancel`, {method: "POST"}); toast("Order cancelled"); state.products = await api("/products"); pages.account(); }
      catch (err) { toast(err.message); }
    });
  },

  colours() { document.title = "Find your colours | Bellevoix Couture"; studio(); },

  about() {
    document.title = "About | Bellevoix Couture";
    main.innerHTML = `<section class="band page know"><div class="know-grid"><div class="frame"><video id="about-film" muted loop playsinline ${still ? "" : `autoplay src="/static/atelier-phone.mp4"`} poster="/static/img/atelier-phone.jpg" aria-label="An animated Bellevoix muse on a gold and aubergine stage. Outfits circle around her, and she changes into each one."></video></div>
      <div class="know-text"><h1 class="script">Get to know us</h1>
      <p class="lede">At Bellevoix Couture, we celebrate the essence of elegance in today’s modern world where luxury meets minimalism. Our creations are designed for those who embrace understated sophistication, blending the latest global trends with timeless craftsmanship.</p>
      <p class="lede">We reimagine Indian artistry, infusing rich textiles seamlessly into contemporary Western couture. The result is a refined expression of minimal fashion, where tradition and modernity come together in harmony, creating pieces that embody grace, culture and innovation.</p>
      <p><a class="gold" href="/shop">Explore the collection</a></p></div></div></section>`;
  },

  privacy() {
    document.title = "Privacy policy | Bellevoix Couture";
    main.innerHTML = `<section class="band page prose"><h1>Privacy policy</h1>
      <h2>Your photo</h2><p>Your photo is used only to find the colours that suit you, and only after you agree. It is made smaller on your device, sent over a secure connection to our server, read in memory and then discarded. The face is cut out first, the background is not analysed, and any colour cast from the light is reduced. Your answers to the quick questions are used for that one reading and are not stored. The photo is never saved to a disk or database, never shared, and never used to train anything. We do not identify you from it. If you add a second or third photo, each is treated in the same way.</p>
      <p>We compare the tone under your eyes with your cheeks, only to suggest colours. We do not search for spots, marks or skin conditions. If you tap a place on your face picture, it is compared with the skin beside it on your own device, and nothing is sent. If you choose a skin topic on the result page, that choice stays on the page. Your Colour Premiere film and poster are made on your own device. In the Wardrobe Mirror, a photo of a garment also stays on your device: only the colour you tap is sent, with your colour result, to give advice.</p>
      <p>Your browser keeps the photo on the page only until you leave or refresh it. Your colour result, not the photo, is kept in this browser tab so Sol can help you, and disappears when you close the tab.</p>
      <h2>Chatting with Sol</h2><p>When AI chat is switched on, the messages you type, your recent chat and your colour result are sent to Google’s Gemini service to write a reply. Google’s own terms apply to that text, and on its free service Google may use it to improve its products. Sol’s replies are read aloud by your browser’s voice when it can report each word, as in Microsoft Edge, and some browsers send that text to the company that makes them to create the sound. In other browsers the reply goes to Gemini to be turned into speech. Photos are never sent to Gemini. Please don’t type private details. We do not store your chat.</p><p>If you record a voice message, the recording goes to Gemini when AI chat is switched on, to write down your words and guess the mood of your voice, so Sol can answer in the same spirit. We never try to work out who is speaking, and we keep no voiceprint. Otherwise your browser does it, which usually means sending your voice to the company that makes the browser. Nothing is recorded until you press the microphone, and we never save a recording.</p>
      <h2>Your account</h2><p>If you choose Continue with Google, Google tells us your name, email address and an account number. We never see your Google password, and nothing else is requested. We store your name, email address, a scrambled (hashed) form of your password, your bag, and the demo orders and addresses you enter. One essential cookie keeps you signed in and remembers your bag. There are no advertising or tracking cookies.</p><p>When you place an order, and if order emails are switched on, your name, email address, address and order details are sent to Brevo, an email service, to deliver one confirmation. We send no marketing.</p></section>`;
  },

  terms() {
    document.title = "Terms | Bellevoix Couture";
    main.innerHTML = `<section class="band page prose"><h1>Terms</h1><h2>A demonstration</h2><p>Bellevoix Couture is a student portfolio project. The pieces, prices and stock are examples. No payment is taken, nothing is shipped, and demo accounts and orders may be cleared at any time.</p>
      <h2>Colour analysis</h2><p>The result is styling guidance, not a medical or scientific assessment. Lighting, cameras, filters and make-up change how skin looks in a photo, so a result can be wrong. Please upload only a photo of yourself, or of someone who has agreed.</p>
      <h2>Sol</h2><p>Sol is an automated stylist, not a person, and can make mistakes. Please check the details on the product page.</p></section>`;
  },

  missing() {
    document.title = "Not found | Bellevoix Couture";
    main.innerHTML = `<section class="band page stack"><h1>This page isn’t here</h1><a class="gold" href="/shop">Explore the collection</a></section>`;
  },
};

const bagRows = bag => bag.items.map(i => `
    <div class="item"><img src="${i.product.image}" alt=""><div><a href="/piece/${i.product.id}">${esc(i.product.name)}</a><p class="quiet">${esc(i.size)}</p>
    <span class="qty"><button data-id="${i.id}" data-q="${i.quantity - 1}" aria-label="One fewer ${esc(i.product.name)}">−</button><span>${i.quantity}</span>
    <button data-id="${i.id}" data-q="${i.quantity + 1}" aria-label="One more ${esc(i.product.name)}" ${i.quantity >= 5 ? "disabled" : ""}>+</button></span></div>
    <div>${money(i.line_total)}<br><button class="text" data-id="${i.id}" data-q="0" aria-label="Remove ${esc(i.product.name)}">Remove</button></div></div>`).join("");
function bindRows(root, redraw) {
  $$("[data-q]", root).forEach(b => b.onclick = async () => {
    try { redraw(await api("/bag/" + b.dataset.id, {method: "PATCH", json: {quantity: +b.dataset.q}})); }
    catch (err) { toast(err.message); }
  });
}
function drawBag(bag) {
  showBag(bag.count);
  main.innerHTML = `<section class="band page"><h1>Your bag</h1>${bag.count ? `<div class="split"><div>${bagRows(bag)}</div>
    <aside class="panel"><div class="sum"><span>${bag.count} ${bag.count === 1 ? "item" : "items"}</span><span>${money(bag.total)}</span></div><div class="sum"><span>Standard delivery</span><span>Free</span></div>
    <div class="sum"><b>Total</b><b>${money(bag.total)}</b></div><a class="gold" href="/checkout">Checkout</a><p class="quiet">Demonstration shop: no payment is taken.</p></aside></div>`
    : `<p class="lede" style="margin:18px 0 28px">Nothing here yet.</p><a class="gold" href="/shop">Explore the collection</a>`}</section>`;
  bindRows(main, drawBag);
}
/* The bag that slides in from the side. */
function openCart(bag, added = false) {
  const cart = $("#cart");
  showBag(bag.count);
  cart.innerHTML = `<div class="cart-head"><h2 id="cart-title">${added ? "Added to your bag" : "Your bag"}</h2><button class="text" id="cart-close">Close</button></div>
    <p>${bag.count} ${bag.count === 1 ? "item" : "items"} in your bag</p><div class="cart-items">${bag.count ? bagRows(bag) : `<p class="lede">Nothing here yet.</p>`}</div>
    <div class="cart-foot"><div class="sum"><b>Total</b><b>${money(bag.total)}</b></div>${bag.count ? `<a class="gold" href="/checkout">Checkout</a>` : ""}<a class="line" href="/shop">Keep shopping</a></div>`;
  bindRows(cart, b => openCart(b));
  $("#cart-close").onclick = () => cart.close();
  if (!cart.open) cart.showModal();
}
$("#cart").addEventListener("click", e => { if (e.target === e.currentTarget) e.currentTarget.close(); });
$("#bag-link").addEventListener("click", async e => {
  if (e.ctrlKey || e.metaKey || e.shiftKey || location.pathname === "/bag" || location.pathname === "/checkout") return;
  e.preventDefault();
  e.stopPropagation();
  try { openCart(await api("/bag")); } catch (err) { toast(err.message); }
});
const STATES = ["Andhra Pradesh", "Assam", "Bihar", "Chhattisgarh", "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Odisha", "Punjab", "Rajasthan", "Tamil Nadu", "Telangana", "Uttar Pradesh", "Uttarakhand", "West Bengal"];

function signIn(joining = false) {
  const params = new URLSearchParams(location.search), query = params.get("next");
  const next = query === "/checkout" ? query : "/account";
  main.innerHTML = `<section class="band page"><h1>${joining ? "Create your account" : "Welcome back"}</h1><p class="quiet" style="margin:14px 0 30px">${next === "/checkout" ? "Sign in or create an account to finish your order. Your bag comes with you." : "Your bag and orders, kept together."}</p>
    ${state.google || state.preview ? `<button class="google" id="google"><svg viewBox="0 0 48 48" width="20" height="20" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.2C12.4 13.7 17.7 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.6-.1-3.1-.4-4.6H24v9h12.9c-.6 3-2.2 5.5-4.8 7.2l7.7 6c4.5-4.2 7.2-10.3 7.2-17.6z"/><path fill="#FBBC05" d="M10.5 28.6a14.5 14.5 0 0 1 0-9.2l-7.9-6.2a24 24 0 0 0 0 21.6z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.7-6c-2.2 1.5-4.9 2.3-8.2 2.3-6.3 0-11.6-4.2-13.5-9.9l-7.9 6.2C6.5 42.6 14.6 48 24 48z"/></svg>Continue with Google</button>
      <p class="error" role="alert">${params.get("google") === "failed" ? "Google sign-in didn’t finish. Please try again, or use your email." : ""}</p>${joining ? "" : `<p class="quiet">New here? Continuing with Google also creates your account and means you agree to ${LEGAL}.</p>`}<p class="or">or use your email</p>` : ""}
    <form class="fields" id="sign">${joining ? `<label for="name">Full name<input id="name" name="name" autocomplete="name" minlength="2" maxlength="80" required></label>` : ""}
    <label for="email">Email<input id="email" name="email" type="email" autocomplete="email" required></label>
    <label for="password">Password<input id="password" name="password" type="password" autocomplete="${joining ? "new-password" : "current-password"}" ${joining ? 'minlength="8"' : ""} maxlength="128" required></label>
    ${joining ? `<p class="quiet">At least 8 characters. This is a demo, so please don’t reuse a real password.</p>` : ""}
    ${joining ? tick("agree-join", `I agree to ${LEGAL}.`) : ""}<p class="error" role="alert"></p><div class="row"><button class="gold">${joining ? "Create account" : "Sign in"}</button><button type="button" class="text" id="swap">${joining ? "I already have an account" : "Create an account"}</button></div></form></section>`;
  if (state.preview && !state.google) $("#google").onclick = () => { $("#google + .error").textContent = "This button is ready and only needs your Google keys: GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET. Until then, only you can see it, on this computer."; };
  if (state.google) $("#google").onclick = () => {
    const box = $("#agree-join");
    if (box && !box.reportValidity()) return; // a new account needs the tick, whichever way it is made
    location.href = "/api/google/start?next=" + encodeURIComponent(next); };
  $("#swap").onclick = () => signIn(!joining);
  $("#sign").onsubmit = async e => {
    e.preventDefault();
    const button = $("#sign .gold");
    button.disabled = true;
    try {
      state.user = await api(joining ? "/signup" : "/login", {method: "POST", json: Object.fromEntries(new FormData(e.target))});
      showUser();
      showBag((await api("/bag")).count);
      go(next, true);
    } catch (err) { $("#sign .error").textContent = err.message; button.disabled = false; }
  };
}

/* ---------- colour analysis ---------- */
/* The same small tick box wherever something is agreed to; its button stays off until it is ticked. */
const tick = (id, words) => `<label class="check" for="${id}"><input type="checkbox" id="${id}" required><span>${words}</span></label>`;
const LEGAL = `the <a href="/privacy" target="_blank">privacy policy</a> and <a href="/terms" target="_blank">terms</a>`;
function needsTick(note) {
  const box = $("[type=checkbox]", note), yes = $("[data-yes]", note);
  yes.disabled = true;
  box.onchange = () => { yes.disabled = !box.checked; };
}
const PRIVACY = ["It is used only to find your colours.", "It is read in memory and never saved to a disk or database.",
  "It is never shared, sent to Google or used for training.", "It is gone from this page when you leave or refresh.", "The same is true of any extra photo you add."];
let photo = null; // a small canvas, held only in this page

async function readPhoto(file) {
  if (!file || (file.type && !file.type.startsWith("image/"))) throw new Error("Please choose a photo.");
  if (file.size > 25e6) throw new Error("Please choose a photo under 25 MB.");
  let bitmap;
  try { bitmap = await createImageBitmap(file, {imageOrientation: "from-image"}); }
  catch { throw new Error("This photo couldn’t be opened. Please use a JPG, PNG or WebP photo."); }
  const scale = Math.min(1, 1000 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  return canvas; // redrawing also removes location and other hidden details
}
async function analyse(canvas, {white, ...answers} = {}, more = []) {
  const parts = await Promise.all([canvas, ...more].map(c => new Promise(done => c.toBlob(done, "image/jpeg", .93)))), blob = new Blob(parts, {type: "image/jpeg"});
  const q = new URLSearchParams({consent: "true", ...answers});
  if (more.length) q.set("sizes", parts.map(p => p.size).join(","));
  if (white) { q.set("white_x", white[0]); q.set("white_y", white[1]); }
  const result = await api("/colour-analysis?" + q, {method: "POST", body: blob, headers: {"Content-Type": "image/jpeg"}});
  state.season = result.season;
  try { sessionStorage.season = result.season; } catch {}
  return result;
}

function studio() {
  photo = null;
  main.innerHTML = `<section class="band page"><h1>Find your colours</h1><p class="lede" style="margin-top:16px">Discover the shades, make-up, jewellery and fabrics that make you glow. Use a photo, or answer five quick questions. It’s up to you.</p>
    <div class="ways"><div class="panel"><h3>Without a photo</h3><p>Sol asks about your skin, jewellery and contrast, then gives you a first guess and a full guide.</p><button class="gold" id="quiz">Answer five questions</button></div>
    <div class="panel"><h3>With a photo</h3><p>Any background works. We cut out your face, then measure your skin at up to seven places. The steps are below.</p><button class="line" id="with-photo">Go to the photo steps</button></div></div>
    <div class="studio"><form class="fields" id="consent"><h3>Before you share a photo</h3><ul style="margin:0;padding-left:20px">${PRIVACY.map(t => `<li>${t}</li>`).join("")}</ul>
    ${tick("agree", `I agree to ${LEGAL}, and this photo is of me or someone who has agreed.`)}
    <input type="file" id="file" accept="image/*" hidden><div class="row"><button class="gold">Choose a photo</button></div><p class="error" role="alert"></p></form>
    <div class="panel"><h3>For the truest result</h3><p>Face a window in daylight, with the lights and flash off.</p><p>Look straight at the camera, without glasses, filters or heavy make-up.</p>
    <p>Your background doesn’t matter. Coloured light does, so step away from neon signs and yellow lamps.</p></div></div></section>`;
  $("#quiz").onclick = () => { openSol(); say("Ask me a few questions"); };
  $("#with-photo").onclick = () => { $("#consent").scrollIntoView({behavior: still ? "auto" : "smooth", block: "center"}); $("#agree").focus({preventScroll: true}); };
  $("#consent").onsubmit = e => { e.preventDefault(); $("#file").click(); };
  $("#file").onchange = async e => {
    try { photo = await readPhoto(e.target.files[0]); prepare(); }
    catch (err) { $("#consent .error").textContent = err.message; }
    e.target.value = "";
  };
}
/* The brightest calm, nearly colourless patch in the photo that isn't washed out. */
function findWhite(canvas) {
  const w = 160, h = Math.round(160 * canvas.height / canvas.width), c = document.createElement("canvas"), size = 8;
  c.width = w;
  c.height = h;
  const pen = c.getContext("2d", {willReadFrequently: true});
  pen.drawImage(canvas, 0, 0, w, h);
  const d = pen.getImageData(0, 0, w, h).data;
  let best = null;
  for (let y = 2; y + size < h - 2; y += 4) for (let x = 2; x + size < w - 2; x += 4) {
    let low = 255, high = 0;
    const sum = [0, 0, 0];
    for (let j = 0; j < size; j++) for (let i = 0; i < size; i++) {
      const at = ((y + j) * w + x + i) * 4, light = (d[at] + 2 * d[at + 1] + d[at + 2]) / 4;
      low = Math.min(low, light);
      high = Math.max(high, light);
      for (let k = 0; k < 3; k++) sum[k] += d[at + k] / size / size;
    }
    const top = Math.max(...sum), tint = 1 - Math.min(...sum) / top;
    if (top < 165 || top > 248 || tint > .2 || high - low > 26) continue;
    const score = top / 255 - tint * 1.5 - (high - low) / 120;
    if (!best || score > best.score) best = {score, at: [(x + size / 2) / w, (y + size / 2) / h]};
  }
  return best && best.at;
}
function prepare(message = "") {
  let white = null;
  main.innerHTML = `<section class="band page"><h1>Find your colours</h1><div class="studio"><div class="photo" id="photo"></div>
    <form class="fields" id="go"><p>Any background is fine: we cut out your face and leave the rest behind. A lamp can tint a photo, and these quick answers help us allow for that. Skip any you’re not sure of.</p>
    ${[["skin", "Your skin is", ["fair", "light", "medium", "tan", "deep"]], ["jewellery", "Which jewellery flatters you more?", ["gold", "silver"]],
      ["veins", "In daylight, your wrist veins look", ["green", "blue"]], ["cloth", "Next to your face, which looks fresher?", ["cream", "white"]]].map(([name, ask, list]) =>
      `<fieldset class="taps"><legend>${ask}</legend><div>${list.map(v => `<label><input type="radio" name="${name}" value="${v}"><span>${{blue: "Blue or purple", green: "Greenish", white: "Pure white"}[v] || v[0].toUpperCase() + v.slice(1)}</span></label>`).join("")}</div></fieldset>`).join("")}
    <fieldset class="taps"><legend>Make it surer with another photo of you (optional)</legend><div id="others"><button type="button" class="line" id="add">Add a photo in different light</button></div></fieldset><input type="file" id="another" accept="image/*" hidden>
    <details><summary><span>Correct the light with something white</span></summary><div><p id="spot" aria-live="polite">If there is a white shirt, paper or wall in your photo, tap it.</p><div class="row" id="guess" hidden><button type="button" class="line" id="is-white">Yes, it’s white</button><button type="button" class="text" id="not-white">No, it isn’t</button></div></div></details>
    <p class="error" role="alert">${esc(message)}</p><div class="row"><button class="gold">Read my colours</button><button type="button" class="text" id="other">Use a different photo</button></div></form></div></section>`;
  photo.setAttribute("role", "img");
  photo.setAttribute("aria-label", "Your photo");
  $("#photo").append(photo);
  const mark = ([x, y]) => {
    $("#photo i")?.remove();
    const ring = document.createElement("i");
    ring.style.left = x * 100 + "%";
    ring.style.top = y * 100 + "%";
    $("#photo").append(ring);
  };
  const use = place => { white = place; mark(place); $("#guess").hidden = true; $("#spot").textContent = "White marked. Tap again to move it."; };
  photo.onclick = e => {
    const box = photo.getBoundingClientRect();
    use([(e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height]);
  };
  // Pressing a chosen answer again clears it.
  let was = null;
  $$(".taps label").forEach(l => {
    l.onpointerdown = () => { was = $("input", l).checked; };
    l.onclick = e => { if (e.target.tagName === "INPUT" && was) { e.target.checked = false; was = null; } };
  });
  const maybe = findWhite(photo); // only a suggestion: it is used once the person agrees
  $("#go details").ontoggle = e => { if (e.target.open && maybe && !white) mark(maybe); };
  if (maybe) {
    $("#guess").hidden = false;
    $("#spot").textContent = "Is the circled spot white in real life?";
    $("#is-white").onclick = () => use(maybe);
    $("#not-white").onclick = () => { $("#photo i")?.remove(); $("#guess").hidden = true; $("#spot").textContent = "If there is something else white, tap it."; };
  }
  $("#other").onclick = studio;
  const more = [];
  $("#add").onclick = () => $("#another").click();
  $("#another").onchange = async e => {
    $("#go .error").textContent = "";
    try {
      const extra = await readPhoto(e.target.files[0]), chip = document.createElement("button");
      more.push(extra);
      Object.assign(chip, {type: "button", className: "extra"});
      chip.setAttribute("aria-label", "Remove this photo");
      chip.append(extra);
      chip.onclick = () => { more.splice(more.indexOf(extra), 1); chip.remove(); $("#add").hidden = false; $("#add").focus(); };
      $("#add").before(chip);
      $("#add").hidden = more.length > 1;
    } catch (err) { $("#go .error").textContent = err.message; }
    e.target.value = "";
  };
  $("#go").onsubmit = async e => {
    e.preventDefault();
    const button = $("#go .gold"), answers = Object.fromEntries(new FormData(e.target));
    button.disabled = true;
    const steps = ["Cutting out your face", "Reading your undertone", "Measuring depth and contrast", "Comparing twelve seasons"];
    let step = 0;
    button.textContent = steps[0];
    const telling = setInterval(() => { button.textContent = steps[Math.min(++step, 3)]; }, 700);
    $("#go .error").textContent = "";
    $("#photo").classList.add("scan");
    try {
      const [result] = await Promise.all([analyse(photo, {white, ...answers}, more), new Promise(r => setTimeout(r, still ? 0 : 2800))]);
      clearInterval(telling);
      if ($("#photo")) showResult(result);
    } catch (err) {
      clearInterval(telling);
      if (!$("#photo")) return;
      $("#photo").classList.remove("scan");
      $("#go .error").textContent = err.message;
      button.disabled = false;
      button.textContent = "Read my colours";
    }
  };
}
function showResult(r) {
  const g = r.guide, names = list => `<div class="shades">${list.map(c => `<span><i style="--c:${c.hex}"></i>${esc(c.name)}</span>`).join("")}</div>`;
  const swatch = c => `<button style="--c:${c.hex}" data-c="${c.hex}" aria-label="${esc(c.name)}" title="${esc(c.name)}"></button>`;
  const scale = k => ({undertone: ["Cool", "Warm"], depth: ["Fair", "Rich"], contrast: ["Soft", "High"], clarity: ["Muted", "Bright"]})[k];
  const meter = k => scale(k) ? `<div class="meter"><i style="--at:${r.meters[k] * 100}%"></i><div class="quiet"><span>${scale(k)[0]}</span><span>${scale(k)[1]}</span></div></div>` : "";
  const fold = (title, value, body) => `<details name="guide"><summary><span>${esc(title)}</span><b>${esc(value)}</b></summary><div>${body}</div></details>`;
  const brief = text => { const [first, ...rest] = text.split(/(?<=[.!?])\s+/); return [first, rest.join(" ")]; };
  const more = (label, body) => `<details class="more"><summary><span>${label}</span></summary><div>${body}</div></details>`;
  const tabs = [["face", "My face"], ["poster", "Poster and film"], ["try", "Try a colour"], ["wear", "How to wear it"], ["pieces", "Pieces for me"]];
  const panel = (key, body) => `<div class="panel-tab" role="tabpanel" id="p-${key}" aria-labelledby="t-${key}" tabindex="-1" ${key === "face" ? "" : "hidden"}>${body}</div>`;
  main.innerHTML = `<section class="band page result"><div class="studio">
      <div class="drape" id="drape" style="--c:${g.best[0].hex}"></div>
      <div class="stack"><div><p class="quiet">Your season</p><h1 class="foil">${esc(r.season)}</h1>
        <p class="lede">${esc(r.summary)}.${r.also ? ` ${esc(r.also)} can suit you too.` : ""}</p></div>
        <div><h3>Wear these</h3><div class="swatches">${g.best.map(swatch).join("")}</div></div>
        <div><h3>Take care with these</h3><div class="swatches care">${g.hard.map(swatch).join("")}</div></div>
        <div id="held" aria-live="polite"></div>
        <div class="row"><button class="gold" id="save-poster">Save my poster</button><button class="text" id="again">${photo ? "Try another photo" : "Start again"}</button></div></div></div></section>
    <div class="tabs" role="tablist" aria-label="Your colour result">${tabs.map(([key, name], i) => `<button role="tab" id="t-${key}" aria-controls="p-${key}" aria-selected="${!i}" ${i ? 'tabindex="-1"' : ""}>${name}</button>`).join("")}</div>
    <section class="band panels">
    ${panel("face", `${g.map ? `<div class="face-map"><div class="mapped" id="mapped"></div><div class="stack"><h2>Your face, mapped</h2>
        <div class="chips-row" role="group" aria-label="Ways to see your face">${[["places", "Places"], ...(g.undertones ? [["undertone", "Undertone"]] : []), ["depth", "Depth"], ["marks", "Tap a mark"]].map(([k, n], i) => `<button class="chip" data-view="${k}" aria-pressed="${!i}">${n}</button>`).join("")}</div>
        <div id="place" aria-live="polite"></div></div></div>` : ""}
      <div class="two"><div><h2>What we read</h2>
        ${g.reading.map(x => fold(x.name === "Together" ? "All together" : x.name, x.value, meter(x.name.toLowerCase()) + `<p>${esc(x.text)}</p>`)).join("")}
        ${fold("How sure we are", r.confidence, `${r.closest.length ? `<p>We repeated your reading under 45 slightly different lights. This is how often each season came first.</p><div class="near">${r.closest.map(c => `<div><span>${esc(c.season)}</span><i style="--at:${c.share}%"></i><span>${c.share}%</span></div>`).join("")}</div>` : ""}${r.tips.map(t => `<p>${esc(t)}</p>`).join("")}`)}</div>
      <div class="kind"><h2>The skin you’re in</h2><p>None of these changes your season. Choose one to dress with in mind.</p>
        <div class="chips-row" role="group" aria-label="Skin topics">${g.skin.map(s => `<button class="chip" data-skin="${s.key}" aria-pressed="false">${esc(s.title)}</button>`).join("")}</div>
        <div id="skin-story" aria-live="polite"></div>
        <p class="quiet">Style advice, not medical advice. We don’t look for marks in your photo; you choose what to tap. If something on your skin is new, sore or changing, a dermatologist can help.</p></div></div>`)}
    ${panel("poster", `<div class="show"><div class="screen"><canvas id="film-canvas" role="img" aria-label="Your colour film"></canvas></div>
      <div class="stack"><h2 class="script" id="show-title">Your Colour Premiere</h2><p class="lede">A 23-second film starring you, in your own colours.</p>
        <div class="row"><button class="gold" id="roll">Play my film</button><button class="line" id="save-poster-2">Save the poster</button><button class="line" id="save-film">Save the film</button></div>
        <p class="quiet" id="film-note" role="status">${photo && r.oval ? "Made on this device. Your photo is never sent anywhere for this." : "Made on this device, using your skin tone. Add a photo to appear in it."}</p></div></div>`)}
    ${panel("try", `<div class="mirror-grid"><div class="cloth" id="cloth"><div id="cloth-face"></div></div>
      <div class="stack"><h2>The Wardrobe Mirror</h2><p class="lede">Will that saree, shirt or lipstick suit you?</p>
        <div class="row"><label class="line pick-colour">Choose a colour <input type="color" id="own-colour" value="#8e2f5c"></label><button class="line" id="own-photo">Use a photo of it</button><input type="file" id="own-file" accept="image/*" hidden></div>
        <div id="own-picture" hidden><canvas id="own-canvas" role="img" aria-label="Your garment. Tap the cloth to choose its colour."></canvas><p class="quiet">Tap the cloth. This photo stays on your device.</p></div>
        <div id="own-answer" aria-live="polite"></div></div></div>`)}
    ${panel("wear", `<h2>Four outfits</h2><div class="outfits">${g.looks.map(l => `<article><div>${l.colours.map(c => `<i style="--c:${c.hex}"></i>`).join("")}</div><h3>${esc(l.name)}</h3><p>${esc(l.text)}</p></article>`).join("")}</div>
      <h2>Your colours in every light</h2><div class="hours">${g.lights.map(l => `<article><div class="lit" style="--c:${l.seen}"><i style="--c:${l.skin}"></i></div><h3>${esc(l.name)}</h3><p>${esc(l.colour.name)}</p>${more("Why", `<p>${esc(l.text)}</p>`)}</article>`).join("")}</div>
      <h2>Your true nudes</h2><div class="nudes">${g.nudes.map(n => `<article><i style="--c:${n.hex}"></i><h3>${esc(n.name)}</h3><p>${esc(n.text)}</p><p class="quiet">${n.hex}</p></article>`).join("")}</div>
      <div class="two"><div>${fold("Everyday neutrals", "", names(g.neutrals))}${fold("Evening colours", "", names(g.evening))}${fold("Jewellery", "", `<p>${esc(r.metal)}, with ${esc(g.gems)}.</p>`)}</div>
        <div>${fold("Fabrics", "", `<p>${esc(g.fabrics[0].toUpperCase() + g.fabrics.slice(1))}.</p>`)}${fold("Prints", "", `<p>${esc(g.prints[0].toUpperCase() + g.prints.slice(1))}.</p>`)}${fold("Make-up, if you wear it", "", Object.entries(g.makeup).map(([k, v]) => `<p><b>${k}</b></p>${names(v)}`).join(""))}</div></div>
      <p class="quiet">The lights and nudes are colour estimates worked out from your measured skin tone.</p>`)}
    ${panel("pieces", `<div class="chosen">${r.products.map(p => `<a class="card" href="/piece/${p.id}"><div class="tile"><img src="${p.image}" alt="${esc(p.name)}" loading="lazy"></div><b>${esc(p.name)}</b><span class="quiet">${money(p.price)}</span><span>${esc(p.reason || "")}</span></a>`).join("")}</div>
      <div class="row"><button class="gold" id="talk">Ask Sol what to wear</button></div>`)}</section>`;
  const open = (key, focus) => {
    tabs.forEach(([k]) => {
      const tab = $("#t-" + k), on = k === key;
      tab.setAttribute("aria-selected", on);
      tab.tabIndex = on ? 0 : -1;
      $("#p-" + k).hidden = !on;
      if (on) { if (focus) tab.focus({preventScroll: true}); tab.scrollIntoView({block: "nearest", inline: "center"}); }
    });
    const bar = $(".tabs"), top = bar.parentElement.offsetTop + $(".result").offsetHeight - 76; // never leave someone half-way down the next tab
    if (scrollY > top) scrollTo({top, behavior: "instant"});
  };
  $$(".tabs button").forEach((b, i, all) => {
    b.onclick = () => open(b.id.slice(2));
    b.onkeydown = e => { const step = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (step) { e.preventDefault(); open(all[(i + step + all.length) % all.length].id.slice(2), true); } };
  });
  let plainFace = null;
  if (photo && r.oval) {
    // The same oval the server read: the face alone, with everything behind it left out.
    const mirror = document.createElement("canvas"), [cx, cy, rx, ry, turn] = r.oval, pen = mirror.getContext("2d"), zoom = 200 / (rx * photo.width);
    mirror.width = 400;
    mirror.height = Math.round(400 * ry / rx);
    pen.translate(200, mirror.height / 2);
    pen.rotate(-turn * Math.PI / 180);
    pen.scale(zoom, zoom);
    pen.drawImage(photo, -cx * photo.width, -cy * photo.height);
    if (r.light && r.light.some(g => Math.abs(g - 1) > .01)) {
      // The same light correction the server used, so the face appears as it would under white studio light.
      const pixels = pen.getImageData(0, 0, mirror.width, mirror.height), d = pixels.data;
      const table = r.light.map(g => Uint8ClampedArray.from({length: 256}, (_, v) => 255 * Math.min(1, (v / 255) ** 2.2 * g) ** (1 / 2.2) + .5));
      for (let i = 0; i < d.length; i += 4) { d[i] = table[0][d[i]]; d[i + 1] = table[1][d[i + 1]]; d[i + 2] = table[2][d[i + 2]]; }
      pen.putImageData(pixels, 0, 0);
    }
    plainFace = document.createElement("canvas"); // the same picture without the measuring circles, for the film
    plainFace.width = mirror.width;
    plainFace.height = mirror.height;
    plainFace.getContext("2d").drawImage(mirror, 0, 0);
    Object.assign(pen, {strokeStyle: "#ffffffb3", lineWidth: 1.6 / zoom});
    for (const [x, y] of r.spots) { // the only places where skin was read
      pen.beginPath();
      pen.arc((x - cx) * photo.width, (y - cy) * photo.height, r.spot_size * photo.width, 0, 7);
      pen.stroke();
    }
    mirror.setAttribute("role", "img");
    mirror.setAttribute("aria-label", "Your face in neutral studio light, without the background");
    $("#drape").append(mirror);
  } else $("#drape").innerHTML = `<i class="skin" style="--c:${r.skin_hex}"></i>`;

  /* One colour at a time: press a swatch, see it by the face, read about it. */
  const hold = c => {
    $("#drape").style.setProperty("--c", c.hex);
    $("#held").innerHTML = `<div class="held"><h3>${esc(c.name)} <em>${esc(c.effect)}</em></h3><p>${esc(brief(c.why)[0])}</p>${brief(c.why)[1] ? more("More about this colour", `<p>${esc(brief(c.why)[1])}</p>`) : ""}</div>`;
    $$("[data-c]").forEach(o => o.setAttribute("aria-pressed", o.dataset.c === c.hex));
  };
  const all = [...g.best, ...g.hard];
  $$("[data-c]").forEach(b => b.onclick = () => hold(all.find(c => c.hex === b.dataset.c)));
  hold(g.best[0]);
  if (g.map && plainFace) { // the same turn and zoom as the face picture, so each circle lands where it was measured
    const [cx, cy, rx, , turn] = r.oval, a = -turn * Math.PI / 180, box = $("#mapped"), size = 200 / (rx * photo.width);
    const face = document.createElement("canvas");
    face.width = plainFace.width;
    face.height = plainFace.height;
    face.getContext("2d").drawImage(plainFace, 0, 0);
    box.append(face);
    const tell = html => { $("#place").innerHTML = `<div class="held">${html}</div>`; };
    const show = p => {
      tell(`<h3><i class="dot" style="--c:${p.hex}"></i>${esc(p.name)} <em>${esc(p.is)}</em></h3><p>${esc(p.why)}</p><p><b>Here, wear.</b> ${esc(p.wear)}</p>`);
      $$("button", box).forEach(b => b.setAttribute("aria-pressed", b.title === p.name));
    };
    g.map.places.forEach(p => {
      const x = (p.x - cx) * photo.width, y = (p.y - cy) * photo.height, b = document.createElement("button");
      b.style.cssText = `left:${(200 + (x * Math.cos(a) - y * Math.sin(a)) * size) / face.width * 100}%;top:${(face.height / 2 + (x * Math.sin(a) + y * Math.cos(a)) * size) / face.height * 100}%;--c:${p.hex}`;
      b.title = p.name;
      b.setAttribute("aria-label", `${p.name}: ${p.is}`);
      b.onclick = () => show(p);
      box.append(b);
    });
    if (g.undertones) box.insertAdjacentHTML("beforeend", `<img class="tint" src="${g.undertones.picture}" alt="Golden and rosy areas of your face">`);
    box.insertAdjacentHTML("beforeend", `<i class="here" hidden></i>`);
    const views = {
      places: () => show(g.map.places.find(p => p.is !== "Your true shade") || g.map.places[0]),
      undertone: () => tell(`<h3>${esc(r.undertone)} undertone</h3><p>${esc(g.undertones.text)}</p><p class="keys"><span><i class="dot" style="--c:#ffbe28"></i>Golden</span><span><i class="dot" style="--c:#ff4682"></i>Rosy</span></p><p>The skin in between is your own middle, and it decides your season.</p>`),
      depth: () => tell(`<h3>${esc(r.depth)} depth</h3><div class="ladder" style="--at:${r.meters.depth * 100}%;--c:${r.skin_hex}"><i></i></div><div class="ends quiet"><span>Fair</span><span>Rich</span></div><p>${esc(brief(g.reading.find(x => x.name === "Depth").text)[1])}</p>`),
      marks: () => tell(`<h3>Tap any spot on your face</h3><p>We compare it with the skin right beside it, and tell you if it is pigment, a flush or only a shadow. This happens on your device.</p>`)
    };
    $$("[data-view]").forEach(b => b.onclick = () => {
      box.dataset.view = b.dataset.view;
      $(".here", box).hidden = true;
      $$("[data-view]").forEach(o => o.setAttribute("aria-pressed", o === b));
      views[b.dataset.view]();
    });
    box.dataset.view = "places";
    views.places();
    face.onclick = e => {
      if (box.dataset.view !== "marks") return;
      const f = face.getBoundingClientRect(), x = (e.clientX - f.left) / f.width, y = (e.clientY - f.top) / f.height, here = $(".here", box);
      here.hidden = false;
      here.style.cssText = `left:${x * 100}%;top:${y * 100}%`;
      const found = readMark(plainFace, x * face.width, y * face.height), [name, text, topic] = MARKS[found];
      const story = topic && g.skin.find(s => s.key === topic);
      tell(`<h3>${name}</h3><p>${text}</p>${story ? `<p><b>To celebrate it.</b> ${esc(story.celebrate.text)}</p><p><b>For a quieter day.</b> ${esc(story.soften.text)}</p>` : ""}`);
    };
  }
  const film = startColourFilm($("#film-canvas"), r, photo && r.oval ? plainFace : null, () => { $("#roll").textContent = "Play it again"; });
  stops.push(film.stop);
  film.poster().then(() => { $("#roll").textContent = "Play my film"; });
  $("#roll").onclick = () => { $("#film-canvas").scrollIntoView({block: "center", behavior: "smooth"}); film.play(); };
  $("#save-poster").onclick = $("#save-poster-2").onclick = () => film.savePoster();
  $("#save-film").hidden = !film.canSave;
  $("#save-film").onclick = () => { $("#film-note").textContent = "Playing your film once more to save it. Please keep this page open for about 23 seconds."; film.saveFilm(); };
  wardrobe(r, plainFace);
  $$("[data-skin]").forEach(b => b.onclick = () => {
    const s = g.skin.find(x => x.key === b.dataset.skin), was = b.getAttribute("aria-pressed") === "true";
    $$("[data-skin]").forEach(o => o.setAttribute("aria-pressed", !was && o === b));
    const side = (name, part) => `<article><h3>${name}</h3><div class="pair">${part.colours.map(c => `<i style="--c:${c.hex}"></i>`).join("")}</div><p>${esc(part.text)}</p></article>`;
    $("#skin-story").innerHTML = was ? "" : `<div class="story"><p>${esc(s.about)}${s.note ? ` ${esc(s.note)}` : ""}</p><div class="sides">${side("To celebrate it", s.celebrate)}${side("For a quieter day", s.soften)}</div></div>`;
  });
  $("#again").onclick = () => photo ? prepare() : studio();
  $("#talk").onclick = () => { openSol(); say("What should I wear?"); };
  scrollTo(0, 0);
  reveal();
}

/* What a tapped place is, next to the skin around it. A shadow takes the same share of red, green and blue light;
   melanin takes more of the blue, and blood more of the green (Tsumura and others, 1999). */
const UNMIX = [[1.821, 0.139, -0.961],
  [-0.098, -1.996, 2.094],
  [-2.612, 2.3, 0.312]];
const MARKS = {
  same: ["Just like the skin beside it", "There is no real difference here. This is simply you."],
  pigment: ["A little more pigment", "Melanin has gathered here. It is your skin protecting itself, and it takes nothing away from your season.", "pigmentation"],
  flush: ["A little rosier", "There is more pink here than beside it. A flush, warmth or a healing mark can all do this.", "rosiness"],
  shadow: ["Only a shadow", "This is the shape of your face and the light, not your skin. Softer light from the front would lift it."],
  light: ["A little lighter", "This spot is paler than the skin beside it, or it is catching the light."],
  feature: ["Not skin", "This looks like an eye, a lip, hair or an edge. Try a spot of skin beside it."]
};
function readMark(canvas, x, y) {
  const r = canvas.width * .028, far = Math.ceil(r * 2.8), pen = canvas.getContext("2d"), side = far * 2 + 1;
  const d = pen.getImageData(Math.round(x) - far, Math.round(y) - far, side, side).data, inner = [], ring = [];
  for (let j = 0; j < side; j++) for (let i = 0; i < side; i++) {
    const away = Math.hypot(i - far, j - far) / r, k = (j * side + i) * 4;
    if (d[k + 3] && (away < .8 || (away > 1.8 && away < 2.8))) (away < .8 ? inner : ring).push([0, 1, 2].map(c => -Math.log(Math.max((d[k + c] / 255) ** 2.2, .001))));
  }
  const middle = (list, c) => list.map(v => v[c]).sort((a, b) => a - b)[list.length >> 1];
  if (ring.length < 40) return "feature";
  const diff = [0, 1, 2].map(c => middle(inner, c) - middle(ring, c)), mean = (diff[0] + diff[1] + diff[2]) / 3;
  const [shade, melanin, blood] = UNMIX.map(row => row[0] * diff[0] + row[1] * diff[1] + row[2] * diff[2]);
  if (Math.abs(mean) > 1.3) return "feature";
  if (Math.max(...diff.map(Math.abs)) < .1) return "same";
  if (mean < -.09) return "light";
  if (Math.max(melanin, blood) < .6 * Math.max(shade, .05)) return "shadow";
  return melanin >= blood ? "pigment" : "flush";
}

/* The Wardrobe Mirror: one colour is sent for advice, never the photo it came from. */
function wardrobe(r, face) {
  const cloth = $("#cloth"), answer = $("#own-answer"), spot = $("#cloth-face");
  if (face) {
    const copy = document.createElement("canvas");
    copy.width = face.width;
    copy.height = face.height;
    copy.getContext("2d").drawImage(face, 0, 0);
    spot.append(copy);
  } else spot.style.background = r.skin_hex;
  let turn = 0, timer = 0;
  const ask = hex => {
    cloth.style.setProperty("--c", hex);
    clearTimeout(timer);
    const mine = ++turn;
    timer = setTimeout(async () => {
      try {
        const a = await api("/colour-check", {method: "POST", json: {hex, skin_hex: r.skin_hex, season: r.season, undertone: r.undertone, contrast: r.contrast, clarity: r.meters.clarity}});
        if (mine !== turn || !answer.isConnected) return;
        answer.innerHTML = `<p class="quiet">Close to ${esc(a.name.toLowerCase())}</p><h3 class="verdict">${esc(a.verdict)}</h3>
          <p>${esc(a.how)}</p>
          <details class="more"><summary><span>Why we say so</span></summary><div><dl class="weigh">${a.parts.map(p => `<div><dt>${esc(p.name)}<span class="pips" role="img" aria-label="${p.points} of 2">${[0, 1].map(i => `<i${i < p.points ? ' class="on"' : ""}></i>`).join("")}</span></dt><dd>${esc(p.text)}</dd></div>`).join("")}</dl></div></details>
          <div><p class="quiet">Pair it with</p>${`<div class="shades">${a.friends.map(c => `<span><i style="--c:${c.hex}"></i>${esc(c.name)}</span>`).join("")}</div>`}</div>`;
      } catch (err) { if (mine === turn) answer.textContent = err.message; }
    }, 250);
  };
  $("#own-colour").oninput = e => ask(e.target.value);
  $("#own-photo").onclick = () => $("#own-file").click();
  $("#own-file").onchange = async e => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const picture = await readPhoto(file), view = $("#own-canvas"), pen = view.getContext("2d", {willReadFrequently: true});
      view.width = 480;
      view.height = Math.round(480 * picture.height / picture.width);
      pen.drawImage(picture, 0, 0, view.width, view.height);
      $("#own-picture").hidden = false;
      const take = (x, y) => { // the middle value of a small patch, so one thread or sequin doesn't decide
        const d = pen.getImageData(Math.max(0, Math.min(view.width - 13, x - 6)), Math.max(0, Math.min(view.height - 13, y - 6)), 13, 13).data;
        const hex = "#" + [0, 1, 2].map(k => { const v = []; for (let i = k; i < d.length; i += 4) v.push(d[i]); return v.sort((a, b) => a - b)[v.length >> 1].toString(16).padStart(2, "0"); }).join("");
        $("#own-colour").value = hex;
        ask(hex);
      };
      view.onclick = ev => { const box = view.getBoundingClientRect(); take(Math.round((ev.clientX - box.left) * view.width / box.width), Math.round((ev.clientY - box.top) * view.height / box.height)); };
      take(view.width >> 1, view.height >> 1);
    } catch (err) { answer.textContent = err.message; }
  };
  ask($("#own-colour").value);
}

/* ---------- Sol ---------- */
const chat = {context: {}, history: [], busy: false, voice: true, sound: null, turn: 0, lang: "auto", tag: "en-IN"};
try { chat.voice = localStorage.solVoice !== "off"; } catch {}
function hush() {
  chat.turn++;
  chat.sound?.pause();
  chat.sound = null;
  chat.type?.(1e9);
  if (chat.lines && (synth?.speaking || synth?.pending)) synth.cancel(); // never cancels the silent warm-up, or the next words start late
  chat.lines = null;
  $("#sol").classList.remove("speaking");
}
/* Microsoft's voices report every word as they say it, so they start at once and the words keep step with them. Other browser
   voices don't, or can't speak the language at all: there Sol uses his own voice from our server, which does. */
const synth = window.speechSynthesis;
let VOICES = [];
const learnVoices = () => { VOICES = synth?.getVoices() || []; };
learnVoices();
synth?.addEventListener?.("voiceschanged", learnVoices);
// Edge writes its Indian voices' names in their own scripts: Bhaskar, Niranjan, Madhur, Gagan, Midhun, Manohar, Valluvar, Mohan.
const MEN = /ভাস্কর|નિરંજન|मधुर|ಗಗನ್|മിഥുൻ|मनोहर|வள்ளுவர்|మోహన్|andrew|brian|prabhat|mohan|madhur|manohar|valluvar|gagan|midhun|bashkar|niranjan|ojas|ryan|guy|christopher|eric|thomas|william|daniel|henri|remy|alvaro|álvaro|conrad|killian|rishi|aaron|arthur|david|mark|ravi|\bmale/i;
function voiceFor(tag, onDevice = false) {
  const score = v => (/natural|neural|online|premium|enhanced/i.test(v.name) ? 8 : /google/i.test(v.name) ? 4 : 0) + (MEN.test(v.name) && !/female/i.test(v.name) ? 10 : 0) + (/andrew|brian/i.test(v.name) ? 3 : 0) + (v.lang === "en-IN" ? 1 : 0);
  return VOICES.filter(v => v.lang.slice(0, 2) === tag.slice(0, 2) && (!onDevice || v.localService)).sort((a, b) => score(b) - score(a))[0];
}
const MUTE = new Set(); // voices that turned out not to report their words
const reports = voice => !!voice && /microsoft|natural/i.test(voice.name) && !MUTE.has(voice.name);
/* Phones only let a page make sound if sound began with a tap, so the first tap plays a moment of silence. */
function unlockSound() {
  if (chat.player) return;
  try { chat.air = new (window.AudioContext || window.webkitAudioContext)(); chat.air.resume(); } catch {}
  chat.player = new Audio("data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA");
  chat.player.play().catch(() => {});
}
function warmVoice() {
  unlockSound();
  if (chat.warm || !synth || !chat.voice) return;
  chat.warm = true;
  const quiet = new SpeechSynthesisUtterance("."), voice = voiceFor(chat.tag);
  if (voice) quiet.voice = voice; // an online voice takes a few seconds to connect the first time
  quiet.volume = 0;
  quiet.onend = quiet.onerror = () => { chat.ready = true; };
  synth.speak(quiet);
}
/* A browser's voice takes 2 or 3 seconds to wake up the first time, so the visitor's first tap wakes it, unheard. */
["pointerdown", "keydown"].forEach(kind => addEventListener(kind, warmVoice, {capture: true, passive: true}));
const hello = new Audio(); // Sol's greeting, recorded, so it can start the moment he is opened
hello.preload = "auto";
addEventListener("load", () => { if (chat.voice && !navigator.connection?.saveData) hello.src = "/static/hello.wav"; });
/* Shows Sol's words as he says them. The words are all in the page from the start, so nothing jumps and screen readers get them at once. */
function typeWords(bubbles) {
  const words = [];
  let at = 0;
  if (still) return;
  bubbles.forEach(b => {
    const parts = b.textContent.split(/(\s+)/);
    b.textContent = "";
    parts.forEach(part => {
      if (part.trim()) { const s = document.createElement("span"); s.className = "word"; s.textContent = part; b.append(s); words.push([at, s]); }
      else b.append(part);
      at += part.length;
    });
    at += 2; // the blank line between two bubbles
  });
  let shown = 0;
  const show = to => { while (words.length && words[0][0] < to) words.shift()[1].classList.add("said"); shown = Math.max(shown, to); if (!words.length && chat.type === show) chat.type = null; };
  chat.type = show;
  let last = performance.now();
  const step = now => { // an even pace fills the gaps between the moments the browser tells us about
    if (!words.length) return;
    if (chat.type === show) {
      const pace = chat.pace || 45;
      show(Math.min(shown + (now - last) / 1000 * pace, chat.limit ?? 1e9));
    } else show(1e9);
    last = now;
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
  setTimeout(() => show(1e9), Math.min(90000, 4000 + at * 190)); // whatever happens, nothing stays hidden
}
// a tap on the chat shows the rest of the words at once
$("#sol-log").addEventListener("click", e => { if (!e.target.closest("a,button,input,label")) chat.type?.(1e9); });
/* Starts Sol's voice and waits, briefly, for its first sound, so the words can appear with it. */
const speakFirst = args => new Promise(done => {
  chat.made = false;
  speak(...args);
  chat.began = done;
  if (!chat.voice || $("#sol").hidden) done();
  setTimeout(() => { if (!chat.made) done(); }, 1300); // a device voice is ready by now
  setTimeout(done, 9000);                              // a voice made by our server takes a few seconds, and the words wait for it
});
/* Plays sound as it arrives and shows each word when it is spoken: between the sounds, the server says how far into the words the next one reaches. */
async function playArriving(answer, text, turn, live) {
  const air = chat.air || (chat.air = new (window.AudioContext || window.webkitAudioContext)()), rate = +answer.headers.get("X-Rate") || 24000;
  air.resume().catch(() => {});
  const reader = answer.body.getReader(), read = new TextDecoder(), playing = [], marks = []; // [when, letters said by then]
  const asked = performance.now();
  let rest = "", reached = 0, at = 0, start = 0, over = false, whole = false;
  chat.sound = {pause: () => { over = true; reader.cancel().catch(() => {}); playing.forEach(p => { try { p.stop(); } catch {} }); }};
  const letters = now => { // how far into the words he is
    if (now <= 0 || !marks.length) return 0;
    const i = marks.findIndex(([when]) => when > now), [a, from] = marks.at(i < 0 ? -1 : i - 1) || [0, 0];
    if (i === 0) return 0;
    if (i > 0) return from + (marks[i][1] - from) * (now - a) / (marks[i][0] - a || 1);
    return Math.min(reached, from + (now - a) * (a > 1 ? from / a : 12)); // the end of this stretch isn't known yet: keep his pace so far, never past what he is saying
  };
  const follow = () => {
    if (over || turn !== chat.turn) return;
    if (air.state !== "running" && performance.now() - asked > 800) { chat.pace = 14; chat.limit = undefined; live(false); return; } // sound is blocked here, so the words don't wait for it
    chat.limit = letters(air.currentTime - (air.outputLatency || 0) - start) + 1;
    if (whole && air.currentTime > at) { chat.limit = undefined; chat.type?.(1e9); live(false); return; }
    setTimeout(follow, 30);
  };
  chat.pace = 400;
  chat.limit = 0;
  const play = coded => {
    const raw = atob(coded), view = new DataView(new ArrayBuffer(raw.length)), wave = new Float32Array(raw.length >> 1);
    for (let i = 0; i < raw.length; i++) view.setUint8(i, raw.charCodeAt(i));
    for (let i = 0; i < wave.length; i++) wave[i] = view.getInt16(i * 2, true) / 32768;
    const sound = air.createBuffer(1, wave.length, rate), source = air.createBufferSource();
    sound.copyToChannel(wave, 0);
    source.buffer = sound;
    source.connect(air.destination);
    if (!start) { start = at = air.currentTime + .12; live(true); chat.began?.(); follow(); }
    if (at < air.currentTime + .02) { const late = air.currentTime + .02 - at; at += late; } // the connection was slow: the next words wait with the sound
    source.start(at);
    at += sound.duration;
    playing.push(source);
  };
  for (;;) {
    const {done, value} = await reader.read().catch(() => ({done: true}));
    if (over || turn !== chat.turn) return;
    if (done) break;
    const lines = (rest + read.decode(value, {stream: true})).split("\n");
    rest = lines.pop();
    for (const line of lines) {
      const piece = JSON.parse(line);
      if (piece.sound) play(piece.sound);
      else { marks.push([start ? at - start : 0, reached]); reached = piece.to; }
    }
  }
  if (!start) throw new Error("no sound");
  marks.push([at - start, text.length + 1]);
  whole = true;
}
async function speak(text, pass, tag = "en-IN") {
  hush();
  chat.began = null;
  chat.pace = 60;
  chat.limit = undefined;
  if (!chat.voice || !text || $("#sol").hidden) return;
  const turn = chat.turn, live = on => { if (turn === chat.turn) $("#sol").classList.toggle("speaking", on); };
  if (synth && !VOICES.length) { // some browsers list their voices a moment after the page opens
    for (let i = 0; i < 8 && !VOICES.length; i++) { await new Promise(done => setTimeout(done, 80)); learnVoices(); }
    if (turn !== chat.turn) return;
  }
  const best = synth && voiceFor(tag);
  if (reports(best)) return sayAloud(text, tag, best, turn, live);
  if (state.ai && pass) {
    chat.made = true;
    try {
      const r = await fetch("/api/voice", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({text, voice: pass})});
      if (turn !== chat.turn) return;
      if (r.ok) return await playArriving(r, text, turn, live);
    } catch {}
    if (turn !== chat.turn) return;
    chat.made = false;
  }
  if (best || (synth && tag.startsWith("en"))) return sayAloud(text, tag, best, turn, live); // our voice is resting
  chat.limit = undefined;
  await null;
  chat.began?.();
  const spoken = state.languages.find(l => l.tag === tag)?.name || "this language";
  $("#sol-note").textContent = `Sol’s ${spoken} voice is resting for a minute, so he is writing to you instead. In Microsoft Edge he can speak most languages without a break.`;
}
let PACE = {}; // letters a second, for each voice
try { PACE = JSON.parse(localStorage.solPace || "{}"); } catch {}
/* Short lines start sooner, and some browsers stop talking in the middle of a long one. */
function sayAloud(text, tag, voice, turn, live, again = false) {
  const lines = (text.match(/[^.!?।]+[.!?।]*\s*/g) || [text]).reduce((out, part) => {
    if (out.length && (out.at(-1) + part).length < 160) out[out.length - 1] += part; else out.push(part);
    return out;
  }, []);
  let begun = false;
  const key = voice?.name || tag, exact = reports(voice), pace = PACE[key] || (tag.startsWith("en") ? 13.5 : /google/i.test(key) ? 14.5 : 10);
  chat.lines = lines.map((words, i) => { // kept in chat, or some browsers forget to finish them
    const line = new SpeechSynthesisUtterance(words.trim());
    const from = text.indexOf(words.trim(), i ? 1 : 0), to = from + words.trim().length;
    if (voice) line.voice = voice;
    line.lang = voice?.lang || tag;
    line.rate = ({tired: .94, sad: .92, worried: .95, upset: .94, excited: 1.1})[chat.mood] || 1.03; // he slows down with a tired voice
    line.pitch = 1.08;
    let since = 0, told = false; // some voices report each word; for the others the pace is learned from how long they took last time
    line.onstart = () => {
      begun = true;
      if (turn !== chat.turn) return;
      since = performance.now();
      chat.pace = pace;
      chat.limit = exact ? from : to;
      if (exact) setTimeout(() => { if (!told && turn === chat.turn && chat.limit === from) { MUTE.add(key); chat.limit = to; } }, 1200);
      chat.began?.();
      live(true);
    };
    line.onboundary = e => { if (turn !== chat.turn || (e.name && e.name !== "word")) return; told = true; chat.limit = from + e.charIndex + 1; chat.type?.(chat.limit); };
    line.onend = () => {
      if (turn !== chat.turn) return;
      if (!told && since && to - from > 25) { PACE[key] = Math.min(24, Math.max(5, (to - from) / ((performance.now() - since) / 1000))); try { localStorage.solPace = JSON.stringify(PACE); } catch {} }
      chat.type?.(to); if (i === lines.length - 1) { chat.type?.(1e9); live(false); } };
    line.onerror = e => { if (begun) live(false); else if (!/interrupted|canceled/.test(e.error)) retry(); };
    return line;
  });
  const retry = () => { // the browser sometimes drops the first try: say it once more with a voice stored on the device
    if (begun || again || turn !== chat.turn) return;
    again = true;
    synth.cancel();
    setTimeout(() => { if (turn === chat.turn) sayAloud(text, tag, voiceFor(tag, true) || voice, turn, live, true); }, 60);
  };
  synth.resume();
  chat.lines.forEach(line => synth.speak(line));
  setTimeout(retry, chat.ready ? 2200 : 5000); // the first time, the voice is only waking up
}
function showVoice() {
  $("#sol-voice").textContent = chat.voice ? "Voice on" : "Voice off";
  $("#sol-voice").setAttribute("aria-pressed", chat.voice);
}
showVoice();
$("#sol-voice").onclick = () => {
  chat.voice = !chat.voice;
  try { localStorage.solVoice = chat.voice ? "on" : "off"; } catch {}
  showVoice();
  if (chat.voice) speak(...(chat.last || [])); else hush();
};
const log = $("#sol-log");
function bubble(html, who = "sol", wide = false) {
  const el = document.createElement("div");
  el.className = `msg ${who}${wide ? " wide" : ""}`;
  el.innerHTML = html;
  log.append(el);
  log.scrollTop = log.scrollHeight;
  return el;
}
/* A blank line in Sol's words starts a new bubble. */
function fill(first, text) {
  const [head, ...rest] = text.split("\n\n");
  first.innerHTML = esc(head);
  return [first, ...rest.map(part => bubble(esc(part)))];
}
/* Opens the full guide; the photo, if there was one, is still only in this page. */
function offerGuide(result, picture = null) {
  const el = bubble(`<button class="gold">See my full colour guide</button>`);
  $("button", el).onclick = async () => {
    if (innerWidth <= 820) closeSol();
    await go("/colours");
    photo = picture;
    showResult(result);
  };
}
const pick = p => `<a class="pick" href="/piece/${p.id}"><img src="${p.image}" alt=""><span><b>${esc(p.name)}</b>${money(p.price)}${p.reason ? `<br>${esc(p.reason)}` : ""}</span></a>`;
const dots = list => `<div class="dots">${list.map(s => `<span><i class="dot" style="--c:${s.hex}"></i>${esc(s.name || "")}</span>`).join("")}</div>`;
function chips(list) {
  $("#sol-chips").innerHTML = list.map(t => `<button class="chip">${esc(t)}</button>`).join("");
  $("#sol-chips").scrollLeft = 0;
  $$("#sol-chips button").forEach(b => b.onclick = () => b.textContent === "Use a photo" ? $("#sol-file").click() : say(b.textContent));
}
function openSol() {
  warmVoice();
  $("#sol").hidden = false;
  $("#sol-open").hidden = true;
  $("#sol-open").setAttribute("aria-expanded", "true");
  if (!log.children.length) {
    const first = state.greeting || {text: "Hey, hello! I’m Sol. How’s your day going?"};
    const bubbles = fill(bubble(""), first.text);
    chat.history.push({role: "sol", text: first.text});
    if (chat.lang === "auto") greet(bubbles, chat.last = [first.text, first.voice]);
    chips(["How are you?", "A friend’s wedding", "Find my colours", "Old Hollywood glam", "Tell me a joke"]);
    $("#sol-note").innerHTML = state.ai ? `Sol is an AI. Chat text goes to Google’s Gemini for his replies; photos never do. <a href="/privacy">Privacy</a>` : `Sol is an automated stylist. <a href="/privacy">Privacy</a>`;
  }
  if (matchMedia("(min-width: 821px)").matches) $("#sol-text").focus();
  if (chat.lang !== "auto" && !chat.met) $("#sol-lang").onchange({target: $("#sol-lang")});
  chat.met = true;
}
function greet(bubbles, last) {
  hush();
  if (!chat.voice) return;
  const turn = chat.turn, live = on => { if (turn === chat.turn) $("#sol").classList.toggle("speaking", on); };
  if (!hello.src) hello.src = "/static/hello.wav";
  chat.sound = hello;
  hello.currentTime = 0;
  chat.pace = 17;
  chat.limit = undefined;
  typeWords(bubbles);
  hello.onplaying = () => live(true);
  hello.onended = () => live(false);
  hello.ontimeupdate = () => { if (turn === chat.turn && hello.duration) chat.limit = last[0].length * hello.currentTime / hello.duration + 14; };
  hello.play().catch(err => { if (turn === chat.turn && err.name !== "AbortError") speak(...last); });
}
function closeSol() {
  rec.job?.drop();
  hush();
  $("#sol").hidden = true;
  $("#sol-open").hidden = false;
  $("#sol-open").setAttribute("aria-expanded", "false");
  $("#sol-open").focus();
}
async function say(text, aloud = true, mood = null) {
  text = text.trim();
  if (!text || chat.busy) return;
  chat.busy = true;
  hush();
  warmVoice();
  if (aloud) bubble(esc(text), "you");
  const wait = bubble(`<span class="typing" aria-label="Sol is typing"><i></i><i></i><i></i></span>`);
  try {
    const context = {...chat.context, ...(state.season ? {season: state.season} : {})};
    const r = await api("/stylist", {method: "POST", json: {message: text, context, history: chat.history.slice(-10), lang: chat.lang, ...(mood ? {mood} : {}), aloud: chat.voice && !!state.ai && !reports(synth && voiceFor(chat.lang === "auto" ? chat.tag || "en-IN" : state.languages.find(l => l.code === chat.lang)?.tag || "en-IN"))}});
    chat.mood = mood;
    chat.context = r.context;
    chat.history.push({role: "you", text}, {role: "sol", text: r.text});
    if (r.profile) { state.season = r.profile.season; try { sessionStorage.season = state.season; } catch {} }
    chat.tag = r.lang;
    await speakFirst(chat.last = [r.text, r.voice, r.lang]);
    log.lang = r.lang;
    typeWords(fill(wait, r.text));
    if (r.swatches.length) bubble(dots(r.swatches));
    if (r.profile) offerGuide(r.profile);
    r.products.forEach(p => log.insertAdjacentHTML("beforeend", pick(p)));
    chips(r.suggestions);
  } catch (err) { wait.textContent = err.message; }
  chat.busy = false;
  wait.scrollIntoView({block: "nearest"});
  log.scrollTop = Math.min(log.scrollHeight, wait.offsetTop - log.offsetTop - 60);
}
$("#sol-open").onclick = openSol;

$("#sol-close").onclick = closeSol;
$("#sol-form").onsubmit = e => { e.preventDefault(); const box = $("#sol-text"); if (!chat.busy) { say(box.value); box.value = ""; } };
$("#sol-lang").onchange = async e => {
  chat.lang = e.target.value;
  while (chat.busy) await new Promise(done => setTimeout(done, 120)); // let Sol finish his sentence first
  if (chat.lang !== e.target.value) return;
  try { localStorage.solLang = chat.lang; } catch {}
  const pick = state.languages.find(l => l.code === chat.lang);
  if (pick) { chat.context = {...chat.context, lang: undefined}; await say(pick.code === "en" ? "Hello" : pick.name, false); }
};

/* ---------- voice messages ---------- */
const rec = {job: null, timer: 0};
const HEAR = window.SpeechRecognition || window.webkitSpeechRecognition;
function recording(on) {
  clearInterval(rec.timer);
  $("#sol-rec").hidden = !on;
  $("#sol-form").hidden = on;
  if (!on) { rec.job = null; return; }
  const begun = Date.now(), show = () => {
    const s = Math.floor((Date.now() - begun) / 1000);
    $("#sol-rec span").textContent = `Listening 0:${String(s).padStart(2, "0")}`;
    if (s >= 45) rec.job?.done();
  };
  show();
  rec.timer = setInterval(show, 500);
  $("#rec-send").focus();
}
const sorry = text => { recording(false); bubble(esc(text)); };
const REFUSED = "I can’t hear you yet, because this browser has the microphone switched off for our site. Allow it next to the address bar, then try again.";

/* With Gemini the recording goes to our server, which has it written down. */
async function record() {
  let mic;
  try { mic = await navigator.mediaDevices.getUserMedia({audio: true}); }
  catch (err) { return sorry(err.name === "NotFoundError" ? "I couldn’t find a microphone on this device." : REFUSED); }
  const kind = ["audio/webm", "audio/mp4", "audio/ogg"].find(k => MediaRecorder.isTypeSupported(k));
  const machine = new MediaRecorder(mic, {...(kind ? {mimeType: kind} : {}), audioBitsPerSecond: 48000}), parts = [];
  let keep = false;
  machine.ondataavailable = e => parts.push(e.data);
  machine.onstop = async () => {
    mic.getTracks().forEach(t => t.stop());
    recording(false);
    if (!keep) return;
    const wait = bubble(`<span class="typing" aria-label="Sol is listening back"><i></i><i></i><i></i></span>`);
    try {
      const sound = new Blob(parts, {type: machine.mimeType});
      const r = await fetch(`/api/listen?consent=true&lang=${chat.lang}`, {method: "POST", headers: {"Content-Type": sound.type || "audio/webm"}, body: sound});
      const data = await r.json();
      wait.remove();
      if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "I couldn’t hear that clearly. Could you try once more?");
      say(data.text, true, data.mood);
    } catch (err) { wait.remove(); bubble(esc(err.message)); }
  };
  rec.job = {done: () => { keep = true; machine.stop(); }, drop: () => machine.stop()};
  machine.start();
  recording(true);
}
/* Without it, the browser's own speech recognition writes the words down, where there is one. */
function dictate() {
  const ear = new HEAR(), pick = state.languages.find(l => l.code === chat.lang);
  let words = "", keep = true, trouble = "";
  ear.lang = pick?.tag || chat.tag;
  ear.continuous = true;
  ear.onresult = e => { words = [...e.results].map(r => r[0].transcript).join(" "); };
  ear.onerror = e => { trouble = e.error; };
  ear.onend = () => {
    recording(false);
    if (trouble === "not-allowed" || trouble === "service-not-allowed") return bubble(esc(REFUSED));
    if (!keep) return;
    if (words.trim()) say(words.slice(0, 500)); else bubble("I couldn’t hear that clearly. Could you try once more, or type it?");
  };
  rec.job = {done: () => ear.stop(), drop: () => { keep = false; ear.abort(); }};
  ear.start();
  recording(true);
}
function listen() {
  hush();
  const ours = state.ai && window.MediaRecorder && navigator.mediaDevices;
  if (!ours && !HEAR) return bubble("This browser can’t take voice messages, but I read every word you type.");
  const start = () => ours ? record() : dictate();
  let agreed = false;
  try { agreed = localStorage.solMic === (ours ? "ours" : "browser"); } catch {}
  if (agreed) return start();
  const note = bubble(`<b>Before you speak</b><span>${ours ? "Your recording goes to Google’s Gemini to write down your words and sense your mood, such as cheerful or tired, so Sol can match it. It never works out who you are, and we never save it." : "Your browser turns your voice into text, which usually means sending it to the company that makes the browser. We never receive the recording."} Please don’t say anything private.</span>
    ${tick("agree-mic-" + log.children.length, `I agree to ${LEGAL}.`)}
    <div class="agree"><button class="gold" data-yes>Start speaking</button><button class="line" data-no>Not now</button></div>`, "sol", true);
  needsTick(note);
  $("[data-no]", note).onclick = () => note.remove();
  $("[data-yes]", note).onclick = () => { note.remove(); try { localStorage.solMic = ours ? "ours" : "browser"; } catch {} start(); };
}
$("#sol-mic").onclick = () => { if (!rec.job && !chat.busy) listen(); };
$("#rec-send").onclick = () => rec.job?.done();
$("#rec-stop").onclick = () => rec.job?.drop();
$("#sol-photo").onclick = () => $("#sol-file").click();
$("#sol-file").onchange = async e => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  // The photo stays on this device until the person agrees.
  const note = bubble(`<b>Before I look at your photo</b><ul>${PRIVACY.map(t => `<li>${t}</li>`).join("")}</ul>
    ${tick("agree-photo-" + log.children.length, `I agree to ${LEGAL}, and this photo is of me or someone who has agreed.`)}
    <div class="agree"><button class="gold" data-yes>Continue</button><button class="line" data-no>Don’t use it</button></div>`, "sol", true);
  needsTick(note);
  $("[data-no]", note).onclick = () => { $(".agree", note).remove(); bubble("Of course. I haven’t looked at it, and it never left your device. I can ask you a few questions instead, if you like."); chips(["Ask me a few questions", "A friend’s wedding", "Tell me a joke"]); };
  $("[data-yes]", note).onclick = async () => {
    $(".agree", note).remove();
    const wait = bubble(`<span class="typing" aria-label="Sol is looking"><i></i><i></i><i></i></span>`);
    try {
      const picture = await readPhoto(file), r = await analyse(picture);
      fill(wait, r.says);
      speak(...(chat.last = [r.says, r.voice]));
      bubble(dots(r.guide.best));
      offerGuide(r, picture);
      r.products.slice(0, 3).forEach(p => log.insertAdjacentHTML("beforeend", pick(p)));
      bubble(`My confidence is ${esc(r.confidence.toLowerCase())}, because light changes how skin looks in a photo. In <a href="/colours">the colour studio</a> you can mark something white for a truer reading.`);
      chat.history.push({role: "sol", text: `Your colour season looks like ${r.season}, with a ${r.undertone.toLowerCase()} undertone.`});
      chips(["What should I wear?", "Why do these suit me?", "Which make-up suits me?", "Which jewellery suits me?", "Colours to avoid"]);
    } catch (err) { wait.textContent = err.message + " We can also do this without a photo."; chips(["Ask me a few questions", "Use a photo", "Something else"]); }
    wait.scrollIntoView({block: "nearest"});
  };
};

/* ---------- moving between pages ---------- */
let watcher;
function reveal() {
  if (still) return;
  watcher ??= new IntersectionObserver(entries => entries.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add("in"); watcher.unobserve(e.target); }
  }), {rootMargin: "0px 0px -8% 0px"});
  $$(".reveal:not(.in)").forEach(el => watcher.observe(el));
}
async function render() {
  const [, name = "", id = ""] = location.pathname.split("/");
  const page = name === "" ? "home" : name;
  stops.forEach(stop => stop());
  stops = [];
  document.title = "Bellevoix Couture";
  $("#nav").classList.remove("open");
  $("#burger").setAttribute("aria-expanded", "false");
  $$("#nav a").forEach(a => a.pathname === "/" + name ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (page !== "colours") photo = null;
  try { await (Object.hasOwn(pages, page) ? pages[page](decodeURIComponent(id)) : pages.missing()); }
  catch (err) { main.innerHTML = `<section class="band page stack"><h1>We couldn’t load this page</h1><p class="lede">${esc(err.message)}</p><button class="gold" id="retry">Try again</button></section>`; $("#retry").onclick = render; }
  onscroll();
  reveal();
}
async function go(url, replace = false) {
  history[replace ? "replaceState" : "pushState"](null, "", url);
  const change = async () => { await render(); scrollTo(0, 0); };
  if (document.startViewTransition && !still) {
    const move = document.startViewTransition(change);
    move.ready.catch(() => {}); // skipped when another page is opened quickly
    move.finished.catch(() => {});
    await move.updateCallbackDone;
  } else await change();
  main.focus({preventScroll: true});
}
document.addEventListener("click", e => {
  const a = e.target.closest("a[href^='/']");
  if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button || a.target) return;
  e.preventDefault();
  if (a.closest("#sol") && innerWidth <= 820) closeSol();
  if ($("#cart").open) $("#cart").close();
  go(a.getAttribute("href"));
});
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (!$("#sol").hidden) closeSol();
  $("#nav").classList.remove("open");
  $("#burger").setAttribute("aria-expanded", "false");
});
$("#burger").onclick = () => $("#burger").setAttribute("aria-expanded", $("#nav").classList.toggle("open"));
addEventListener("popstate", render);
window.onscroll = () => {
  $("#top").classList.toggle("solid", scrollY > 40 || $("#nav").classList.contains("open"));
  const threads = $(".threads");
  if (threads && !still) {
    const box = threads.getBoundingClientRect();
    threads.style.setProperty("--draw", Math.max(0, Math.min(1, (innerHeight - box.top) / (box.height + innerHeight * .3))));
  }
};

(async () => {
  try { state.season = sessionStorage.season || null; } catch {}
  const [me, products, bag, config] = await Promise.all([api("/me"), api("/products"), api("/bag"), api("/config")].map(p => p.catch(() => null)));
  state.user = me?.user || null;
  state.products = products || [];
  state.ai = !!config?.ai_chat;
  state.google = !!config?.google;
  state.preview = ["localhost", "127.0.0.1"].includes(location.hostname); // the owner's own computer
  state.languages = config?.languages || [];
  $("#sol-lang").insertAdjacentHTML("beforeend", state.languages.map(l => `<option value="${l.code}" lang="${l.code}">${esc(l.name)}</option>`).join(""));
  try { if (state.languages.some(l => l.code === localStorage.solLang)) $("#sol-lang").value = chat.lang = localStorage.solLang; } catch {}
  state.greeting = config?.greeting;
  showUser();
  showBag(bag?.count || 0);
  showWishes();
  await render();
})();
