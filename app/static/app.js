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

/* ---------- pieces ---------- */
const card = p => `<a class="card reveal" href="/piece/${p.id}"><div class="tile"><img src="${p.image}" alt="${esc(p.name)}" loading="lazy"></div>
  <b>${esc(p.name)}</b><span class="quiet">${p.in_stock ? money(p.price) : "Sold out"}</span></a>`;
const find = id => state.products.find(p => p.id === id);
const tile = id => { const p = find(id); return p ? `<a class="tile" href="/piece/${id}"><img src="${p.image}" alt="" loading="lazy"><span>${esc(p.name)}</span></a>` : ""; };
const deco = `<div class="deco reveal"><i></i></div>`;
const HALL = ["aurum-column-gown", "rani-noir-lehenga", "ruby-siren-gown", "heritage-zardozi-lehenga", "violet-premiere-gown", "fan-motif-skirt-set", "gilded-marquee-gown", "aubergine-silk-saree"];
const STARS = [[8, 20, 0], [17, 62, 1.6], [31, 12, .8], [68, 16, 2.1], [84, 58, .4], [92, 26, 1.2]].map(([x, y, d]) => `<i class="star" style="left:${x}%;top:${y}%;animation-delay:${d}s"></i>`).join("");
let stops = [];
const FAN = ["#5b1228", "#c4122f", "#cf9420", "#0b6b4f", "#12707a", "#1d3f86", "#5a1550", "#b9a5dc"];

const pages = {
  home() {
    const words = `<div class="film-text"><h1>Where luxury meets minimalism</h1>
        <p class="lede">Indian artistry in modern Western couture.</p>
        <div class="row"><a class="gold" href="/shop">Explore the collection</a><a class="line" href="/colours">Find your colours</a>
        <button class="text" id="replay">Replay film</button></div></div>`;
    const film = `<video id="film" muted playsinline preload="auto" poster="/static/img/film-${still ? "last" : "first"}.jpg"><source src="/static/film.mp4" type="video/mp4"></video>`;
    const hung = HALL.map(find).filter(Boolean);
    const glam = state.products.filter(p => p.category === "Hollywood Glam");
    main.innerHTML = `${still ? `<section class="film" aria-label="Bellevoix film">${film}${words}</section>` : `
    <section class="walk" aria-label="Walk through the Bellevoix gallery"><div class="stage">
      <div class="world"><i class="plane floor"></i><i class="plane roof"></i><i class="plane west"></i><i class="plane east"></i>
        ${hung.map(p => `<a class="hung" href="/piece/${p.id}"><span class="frame"><img src="${p.image}" alt=""></span><span class="plaque">${esc(p.name)}<br>${money(p.price)}</span></a>`).join("")}
        <div class="end-wall"><i class="logo" aria-hidden="true"></i><h2>Your entrance awaits</h2><a class="gold" href="/shop">Step into the collection</a></div></div>
      ${film}<div class="door left" aria-hidden="true"><canvas></canvas></div><div class="door right" aria-hidden="true"><canvas></canvas></div>
      ${words}<a class="text skip-walk" href="#after">Skip the gallery</a></div></section>`}
    <div id="after"></div>
    <section class="band know">
      <svg class="threads" viewBox="0 0 1200 700" preserveAspectRatio="none" aria-hidden="true">
        <path pathLength="1" d="M-20 90C160-40 250 220 190 380S20 640 170 720"/><path pathLength="1" d="M-20 210C120 60 330 160 300 400S140 620 330 720"/><path pathLength="1" d="M900-20c-70 160 210 190 150 340s120 190 190 160"/></svg>
      <div class="know-grid"><div class="frame reveal"><img src="/static/img/film-portrait.jpg" alt="A model in a black velvet gown with gold embroidery and a gold satin train" style="aspect-ratio:4/5"></div>
      <div class="know-text"><h2 class="script reveal">Get to know us</h2>
        <p class="lede reveal">At Bellevoix Couture, we celebrate the essence of elegance in today’s modern world where luxury meets minimalism. Our creations are designed for those who embrace understated sophistication, blending the latest global trends with timeless craftsmanship.</p>
        <p class="lede reveal">We reimagine Indian artistry, infusing rich textiles seamlessly into contemporary Western couture.</p>
        <p class="reveal"><a class="line" href="/about">Read our story</a></p></div></div>
    </section>
    ${still ? `<section class="band" style="padding-top:0"><div class="gallery">
      <a class="frame reveal" href="/piece/heritage-zardozi-lehenga"><img src="${find("heritage-zardozi-lehenga")?.image}" alt="Heritage Zardozi Lehenga" style="object-position:70% 50%"></a>
      <div class="rail">${deco}<div class="tiles">${["rani-noir-lehenga", "seville-mermaid-gown", "noir-backless-dress"].map(tile).join("")}</div>
      ${deco}<div class="tiles">${["fan-motif-skirt-set", "aurum-column-gown", "aubergine-silk-saree"].map(tile).join("")}</div>${deco}</div></div>
    </section>` : ""}
    <section class="glam"><i class="beam"></i><i class="beam two"></i>${STARS}
      <h2 class="script reveal">Hollywood glam</h2><p class="lede reveal">Satin, sequins and a slow walk down the staircase. Our love letter to the red carpets of the 1990s.</p>
      ${still ? `<div class="grid">${glam.map(card).join("")}</div>` : `<div class="ring-area"><div class="ring">${glam.map(p => `<a href="/piece/${p.id}" aria-label="${esc(p.name)}, ${money(p.price)}"><img src="${p.image}" alt="" draggable="false"></a>`).join("")}</div></div>
      <p class="ring-name" aria-hidden="true"></p><div class="row"><button class="line" data-turn="-1">Previous</button><a class="gold" href="/shop?type=Hollywood%20Glam">See the glam edit</a><button class="line" data-turn="1">Next</button></div>`}
    </section>
    <section class="band colours">
      <div class="fan reveal" aria-hidden="true">${FAN.map((c, i) => `<i style="--c:${c};--r:${(i - 3.5) * 13}deg"></i>`).join("")}</div>
      <div class="stack reveal"><h2>Wear the colours that love you back</h2>
        <p class="lede">Share one daylight photo. We’ll read your undertone, depth and contrast, then show your palette and the pieces that belong in it. Your photo is never saved.</p>
        <a class="gold" href="/colours">Find your colours</a></div>
    </section>
    <section class="band"><h2 class="reveal" style="margin-bottom:36px">For the evening ahead</h2>
      <div class="grid">${["sovereign-opera-gown", "midnight-train-gown", "amethyst-off-shoulder-gown", "heritage-zardozi-lehenga", "scarlet-chiffon-gown", "sapphire-halo-earrings", "ivory-tailored-blazer", "filigree-bangle-set"].map(find).filter(Boolean).map(card).join("")}</div>
      <p style="margin-top:40px"><a class="line" href="/shop">See every piece</a></p></section>`;
    const video = $("#film");
    $("#replay").onclick = () => { video.currentTime = 0; video.play().catch(() => {}); };
    if (still) return;
    stops.push(startWalk($(".walk")));
    if (glam.length > 4) stops.push(startRing($(".glam"), i => {
      const p = glam[i];
      $(".ring-name").innerHTML = `<b>${esc(p.name)}</b>${money(p.price)}`;
    }));
    $(".skip-walk").onclick = e => { e.preventDefault(); $("#after").scrollIntoView({behavior: "smooth"}); };
  },

  shop() {
    document.title = "Collection | Bellevoix Couture";
    const kinds = ["All", ...new Set(state.products.map(p => p.category))];
    const wanted = new URLSearchParams(location.search).get("type");
    let kind = kinds.includes(wanted) ? wanted : "All", sort = "featured";
    main.innerHTML = `<section class="band page"><h1>The collection</h1>
      <div class="filters">${kinds.map(k => `<button data-kind="${esc(k)}">${esc(k)}</button>`).join("")}
      <label for="sort">Sort by <select id="sort"><option value="featured">Featured</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option></select></label></div>
      <div class="grid" id="grid"></div></section>`;
    const draw = () => {
      const list = state.products.filter(p => kind === "All" || p.category === kind);
      if (sort !== "featured") list.sort((a, b) => (sort === "low" ? 1 : -1) * (a.price - b.price));
      $("#grid").innerHTML = list.map(card).join("");
      $$("[data-kind]").forEach(b => b.setAttribute("aria-pressed", b.dataset.kind === kind));
      reveal();
    };
    $$("[data-kind]").forEach(b => b.onclick = () => {
      kind = b.dataset.kind;
      history.replaceState(null, "", kind === "All" ? "/shop" : "/shop?type=" + encodeURIComponent(kind));
      draw();
    });
    $("#sort").onchange = e => { sort = e.target.value; draw(); };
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
      <div class="frame"><img src="${p.image}" alt="${esc(p.name)}"></div>
      <form class="stack" id="add"><h1>${esc(p.name)}</h1><p class="price">${money(p.price)}</p><p class="lede">${esc(p.description)}</p>
        <p><span class="dot" style="--c:${p.hex}"></span>${esc(p.colour)}</p>
        <fieldset class="sizes"><legend>Size</legend>${p.sizes.map(s => `<label><input type="radio" name="size" value="${esc(s)}" ${only ? "checked" : ""} required><span>${esc(s)}</span></label>`).join("")}</fieldset>
        <div class="row"><button class="gold" ${p.in_stock ? "" : "disabled"}>${p.in_stock ? "Add to bag" : "Sold out"}</button>
        <button type="button" class="line" id="ask">Ask Sol about this</button></div><p class="error" role="alert"></p></form></div></section>
      <section class="band" style="padding-top:0"><h2 style="margin-bottom:30px">Lovely together</h2><div class="grid">${like.map(card).join("")}</div></section>`;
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
    main.innerHTML = `<section class="band page thanks">${still ? "" : STARS}<i class="logo"></i><h1 class="script">Thank you for shopping with us</h1>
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
    main.innerHTML = `<section class="band page know"><div class="know-grid"><div class="frame"><img src="${find("rani-noir-lehenga")?.image}" alt="A black and gold lehenga" style="aspect-ratio:3/4"></div>
      <div class="know-text"><h1 class="script">Get to know us</h1>
      <p class="lede">At Bellevoix Couture, we celebrate the essence of elegance in today’s modern world where luxury meets minimalism. Our creations are designed for those who embrace understated sophistication, blending the latest global trends with timeless craftsmanship.</p>
      <p class="lede">We reimagine Indian artistry, infusing rich textiles seamlessly into contemporary Western couture. The result is a refined expression of minimal fashion, where tradition and modernity come together in harmony, creating pieces that embody grace, culture and innovation.</p>
      <p><a class="gold" href="/shop">Explore the collection</a></p></div></div></section>`;
  },

  privacy() {
    document.title = "Privacy policy | Bellevoix Couture";
    main.innerHTML = `<section class="band page prose"><h1>Privacy policy</h1>
      <h2>Your photo</h2><p>Your photo is used only to find the colours that suit you, and only after you agree. It is made smaller on your device, sent over a secure connection to our server, read in memory and then discarded. It is never saved to a disk or database, never shared, and never used to train anything. We do not identify you from it.</p>
      <p>Your browser keeps the photo on the page only until you leave or refresh it. Your colour result, not the photo, is kept in this browser tab so Sol can help you, and disappears when you close the tab.</p>
      <h2>Chatting with Sol</h2><p>When AI chat is switched on, the messages you type, your recent chat and your colour result are sent to Google’s Gemini service to write a reply. Google’s own terms apply to that text. Sol’s replies are also sent there to be turned into speech. If that is unavailable, your browser’s own voice reads them. Photos are never sent to Gemini. Please don’t type private details. We do not store your chat.</p>
      <h2>Your account</h2><p>We store your name, email address, a scrambled (hashed) form of your password, your bag, and the demo orders and addresses you enter. One essential cookie keeps you signed in and remembers your bag. There are no advertising or tracking cookies.</p><p>When you place an order, and if order emails are switched on, your name, email address, address and order details are sent to Brevo, an email service, to deliver one confirmation. We send no marketing.</p></section>`;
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
  const query = new URLSearchParams(location.search).get("next");
  const next = query === "/checkout" ? query : "/account";
  main.innerHTML = `<section class="band page"><h1>${joining ? "Create your account" : "Welcome back"}</h1><p class="quiet" style="margin:14px 0 30px">${next === "/checkout" ? "Sign in or create an account to finish your order. Your bag comes with you." : "Your bag and orders, kept together."}</p>
    <form class="fields" id="sign">${joining ? `<label for="name">Full name<input id="name" name="name" autocomplete="name" minlength="2" maxlength="80" required></label>` : ""}
    <label for="email">Email<input id="email" name="email" type="email" autocomplete="email" required></label>
    <label for="password">Password<input id="password" name="password" type="password" autocomplete="${joining ? "new-password" : "current-password"}" ${joining ? 'minlength="8"' : ""} maxlength="128" required></label>
    ${joining ? `<p class="quiet">At least 8 characters. This is a demo, so please don’t reuse a real password.</p>` : ""}
    <p class="error" role="alert"></p><div class="row"><button class="gold">${joining ? "Create account" : "Sign in"}</button><button type="button" class="text" id="swap">${joining ? "I already have an account" : "Create an account"}</button></div></form></section>`;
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
const PRIVACY = ["It is used only to find your colours.", "It is read in memory and never saved to a disk or database.",
  "It is never shared, sent to Google or used for training.", "It is gone from this page when you leave or refresh."];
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
async function analyse(canvas, {white, jewellery = "unsure"} = {}) {
  const blob = await new Promise(done => canvas.toBlob(done, "image/jpeg", .93));
  const q = new URLSearchParams({consent: "true", jewellery});
  if (white) { q.set("white_x", white[0]); q.set("white_y", white[1]); }
  const result = await api("/colour-analysis?" + q, {method: "POST", body: blob, headers: {"Content-Type": "image/jpeg"}});
  state.season = result.season;
  try { sessionStorage.season = result.season; } catch {}
  return result;
}

function studio() {
  photo = null;
  main.innerHTML = `<section class="band page"><h1>Find your colours</h1><p class="lede" style="margin-top:16px">One clear daylight photo is all it takes.</p>
    <div class="studio"><form class="fields" id="consent"><h3>Before you share a photo</h3><ul style="margin:0;padding-left:20px">${PRIVACY.map(t => `<li>${t}</li>`).join("")}</ul>
    <label class="check" for="agree"><input type="checkbox" id="agree" required><span>I agree to the <a href="/privacy">privacy policy</a> and <a href="/terms">terms</a>, and this photo is of me or someone who has agreed.</span></label>
    <input type="file" id="file" accept="image/*" hidden><div class="row"><button class="gold">Choose a photo</button></div><p class="error" role="alert"></p></form>
    <div class="panel"><h3>For the truest result</h3><p>Face a window in daylight, with the lights and flash off.</p><p>Look straight at the camera, without glasses, filters or heavy make-up.</p>
    <p>Hold a sheet of white paper beside your face, or wear something white. Marking it lets us correct the light.</p></div></div></section>`;
  $("#consent").onsubmit = e => { e.preventDefault(); $("#file").click(); };
  $("#file").onchange = async e => {
    try { photo = await readPhoto(e.target.files[0]); prepare(); }
    catch (err) { $("#consent .error").textContent = err.message; }
    e.target.value = "";
  };
}
function prepare(message = "") {
  let white = null;
  main.innerHTML = `<section class="band page"><h1>Find your colours</h1><div class="studio"><div class="photo" id="photo"></div>
    <form class="fields" id="go"><h3>Tap something white</h3><p>A white shirt, paper or wall in the photo works. This corrects warm or cool light and makes the result much more reliable.</p><p class="quiet" id="spot">Nothing marked yet. You can continue without it.</p>
    <fieldset class="sizes"><legend>Which jewellery flatters you more?</legend>${[["gold", "Gold"], ["silver", "Silver"], ["unsure", "Both, or not sure"]].map(([v, t]) => `<label><input type="radio" name="jewellery" value="${v}" ${v === "unsure" ? "checked" : ""}><span>${t}</span></label>`).join("")}</fieldset>
    <p class="error" role="alert">${esc(message)}</p><div class="row"><button class="gold">Read my colours</button><button type="button" class="text" id="other">Use a different photo</button></div></form></div></section>`;
  photo.setAttribute("role", "img");
  photo.setAttribute("aria-label", "Your photo");
  $("#photo").append(photo);
  photo.onclick = e => {
    const box = photo.getBoundingClientRect();
    white = [(e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height];
    $("#photo i")?.remove();
    const ring = document.createElement("i");
    ring.style.left = white[0] * 100 + "%";
    ring.style.top = white[1] * 100 + "%";
    $("#photo").append(ring);
    $("#spot").textContent = "White marked. Tap again to move it.";
  };
  $("#other").onclick = studio;
  $("#go").onsubmit = async e => {
    e.preventDefault();
    const button = $("#go .gold"), jewellery = new FormData(e.target).get("jewellery");
    button.disabled = true;
    button.textContent = "Reading your colours";
    $("#go .error").textContent = "";
    $("#photo").classList.add("scan");
    try {
      const [result] = await Promise.all([analyse(photo, {white, jewellery}), new Promise(r => setTimeout(r, still ? 0 : 1600))]);
      if ($("#photo")) showResult(result);
    } catch (err) {
      if (!$("#photo")) return;
      $("#photo").classList.remove("scan");
      $("#go .error").textContent = err.message;
      button.disabled = false;
      button.textContent = "Read my colours";
    }
  };
}
function showResult(r) {
  const button = c => `<button style="--c:${c}" data-c="${c}" aria-label="Try ${c}"></button>`;
  main.innerHTML = `<section class="band page"><div class="studio"><div class="stack" style="width:100%"><div class="drape" id="drape" style="--c:${r.palette[0]};width:100%"></div>
      <p class="quiet">Press a colour to hold it up to your face. The rings show the only places we read your skin.</p></div>
    <div class="stack"><p>Your season</p><h1 class="foil">${esc(r.season)}</h1><p class="lede">${esc(r.summary)}.${r.also ? ` You sit close to neutral, so <b>${esc(r.also)}</b> shades can suit you too.` : ""}</p>
      <h3>Colours that love you</h3><div class="swatches">${r.palette.map(button).join("")}</div>
      <h3>Wear with care</h3><div class="swatches care">${r.care.map(button).join("")}</div>
      <dl class="facts"><div><dt>Undertone</dt><dd>${esc(r.undertone)}</dd></div><div><dt>Depth</dt><dd>${esc(r.depth)}</dd></div><div><dt>Contrast</dt><dd>${esc(r.contrast)}</dd></div><div><dt>Best metal</dt><dd>${esc(r.metal)}</dd></div>
      <div><dt>Skin colour read</dt><dd><span class="dot" style="--c:${r.skin_hex}"></span>${r.skin_hex}</dd></div><div><dt>Confidence</dt><dd>${esc(r.confidence)}</dd></div></dl>
      ${r.tips.length ? `<div class="quiet">${r.tips.map(t => `<p>${esc(t)}</p>`).join("")}</div>` : ""}
      <div class="row"><button class="gold" id="talk">Ask Sol what to wear</button><button class="line" id="again">Adjust or try again</button></div></div></div></section>
    <section class="band" style="padding-top:0"><h2 style="margin-bottom:30px">Pieces in your palette</h2><div class="grid">${r.products.map(card).join("")}</div></section>`;
  const round = document.createElement("canvas"), [cx, cy, half] = r.face;
  round.width = round.height = 420;
  round.getContext("2d").drawImage(photo, (cx - half) * photo.width, cy * photo.height - half * photo.width, half * 2 * photo.width, half * 2 * photo.width, 0, 0, 420, 420);
  const pen = round.getContext("2d"), zoom = 420 / (half * 2 * photo.width);
  pen.strokeStyle = "#fff";
  pen.lineWidth = 3;
  pen.shadowColor = "#000";
  pen.shadowBlur = 4;
  for (const [x, y] of r.spots) {
    pen.beginPath();
    pen.arc((x - cx + half) * photo.width * zoom, ((y - cy) * photo.height + half * photo.width) * zoom, r.spot_size * photo.width * zoom, 0, 7);
    pen.stroke();
  }
  $("#drape").append(round);
  $$("[data-c]").forEach(b => b.onclick = () => {
    $("#drape").style.setProperty("--c", b.dataset.c);
    $$("[data-c]").forEach(o => o.setAttribute("aria-pressed", o === b));
  });
  $("#again").onclick = () => prepare();
  $("#talk").onclick = () => { openSol(); say("What would suit my colours?"); };
  scrollTo(0, 0);
  reveal();
}

/* ---------- Sol ---------- */
const chat = {context: {}, history: [], busy: false, voice: true, sound: null, turn: 0};
try { chat.voice = localStorage.solVoice !== "off"; } catch {}
function hush() {
  chat.turn++;
  chat.sound?.pause();
  chat.sound = null;
  window.speechSynthesis?.cancel();
  $("#sol").classList.remove("speaking");
}
/* Sol's own voice comes from our server. If it is resting, the browser's most
   natural male voice is used instead. */
async function speak(text, pass) {
  hush();
  if (!chat.voice || !text || $("#sol").hidden) return;
  const turn = chat.turn, live = on => { if (turn === chat.turn) $("#sol").classList.toggle("speaking", on); };
  if (state.ai && pass) {
    try {
      const r = await fetch("/api/voice", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({text, voice: pass})});
      if (turn !== chat.turn) return;
      if (r.ok) {
        const url = URL.createObjectURL(await r.blob());
        if (turn !== chat.turn) return URL.revokeObjectURL(url);
        chat.sound = new Audio(url);
        chat.sound.onplay = () => live(true);
        chat.sound.onended = () => { live(false); URL.revokeObjectURL(url); };
        return await chat.sound.play();
      }
    } catch (err) { if (err.name === "NotAllowedError") return; }
    if (turn !== chat.turn) return;
  }
  const synth = window.speechSynthesis;
  if (!synth) return;
  let voices = synth.getVoices();
  if (!voices.length) {
    await new Promise(done => { synth.addEventListener("voiceschanged", done, {once: true}); setTimeout(done, 700); });
    voices = synth.getVoices();
    if (turn !== chat.turn) return;
  }
  const men = /andrew|brian|prabhat|ryan|guy|christopher|eric|thomas|william|daniel|rishi|aaron|arthur|david|mark|ravi|male/i;
  const score = v => (/natural|neural|online|premium|enhanced/i.test(v.name) ? 8 : 0) + (men.test(v.name) && !/female/i.test(v.name) ? 10 : 0) + (/andrew|brian/i.test(v.name) ? 3 : 0) + (v.lang === "en-IN" ? 1 : 0);
  const best = voices.filter(v => v.lang.startsWith("en")).sort((a, b) => score(b) - score(a))[0];
  const line = new SpeechSynthesisUtterance(text);
  if (best) line.voice = best;
  line.rate = 1.03;
  line.pitch = 1.1;
  line.onstart = () => live(true);
  line.onend = line.onerror = () => live(false);
  synth.speak(line);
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
const pick = p => `<a class="pick" href="/piece/${p.id}"><img src="${p.image}" alt=""><span><b>${esc(p.name)}</b>${money(p.price)}${p.reason ? `<br>${esc(p.reason)}` : ""}</span></a>`;
const dots = list => `<div class="dots">${list.map(s => `<span><i class="dot" style="--c:${s.hex}"></i>${esc(s.name || "")}</span>`).join("")}</div>`;
function chips(list) {
  $("#sol-chips").innerHTML = list.map(t => `<button class="chip">${esc(t)}</button>`).join("");
  $$("#sol-chips button").forEach(b => b.onclick = () => b.textContent === "Find my colours" ? $("#sol-file").click() : say(b.textContent));
}
function openSol() {
  $("#sol").hidden = false;
  $("#sol-open").hidden = true;
  $("#sol-open").setAttribute("aria-expanded", "true");
  if (!log.children.length) {
    const hello = state.greeting || {text: "Hey, hello! I’m Sol. How’s your day going?"};
    bubble(esc(hello.text));
    chat.history.push({role: "sol", text: hello.text});
    speak(...(chat.last = [hello.text, hello.voice]));
    chips(["Old Hollywood glam", "A friend’s wedding", "What goes with emerald?", "Tell me a joke", "Find my colours"]);
    $("#sol-note").innerHTML = state.ai ? `Sol is an AI. Chat text goes to Google’s Gemini for his replies and voice; photos never do. <a href="/privacy">Privacy</a>` : `Sol is an automated stylist. <a href="/privacy">Privacy</a>`;
  }
  if (matchMedia("(min-width: 821px)").matches) $("#sol-text").focus();
}
function closeSol() {
  hush();
  $("#sol").hidden = true;
  $("#sol-open").hidden = false;
  $("#sol-open").setAttribute("aria-expanded", "false");
  $("#sol-open").focus();
}
async function say(text) {
  text = text.trim();
  if (!text || chat.busy) return;
  chat.busy = true;
  hush();
  bubble(esc(text), "you");
  const wait = bubble(`<span class="typing" aria-label="Sol is typing"><i></i><i></i><i></i></span>`);
  try {
    const context = {...chat.context, ...(state.season ? {season: state.season} : {})};
    const r = await api("/stylist", {method: "POST", json: {message: text, context, history: chat.history.slice(-10)}});
    chat.context = r.context;
    chat.history.push({role: "you", text}, {role: "sol", text: r.text});
    wait.innerHTML = esc(r.text);
    speak(...(chat.last = [r.text, r.voice]));
    if (r.swatches.length) bubble(dots(r.swatches));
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
$("#sol-photo").onclick = () => $("#sol-file").click();
$("#sol-file").onchange = async e => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  // The photo stays on this device until the person agrees.
  const note = bubble(`<b>Before I look at your photo</b><ul>${PRIVACY.map(t => `<li>${t}</li>`).join("")}</ul>
    <span>By agreeing, you accept the <a href="/privacy">privacy policy</a> and <a href="/terms">terms</a>, and confirm the photo is of you or someone who has agreed.</span>
    <div class="agree"><button class="gold" data-yes>I agree</button><button class="line" data-no>Don’t use it</button></div>`, "sol", true);
  $("[data-no]", note).onclick = () => { $(".agree", note).remove(); bubble("Of course. I haven’t looked at it, and it never left your device."); };
  $("[data-yes]", note).onclick = async () => {
    $(".agree", note).remove();
    const wait = bubble(`<span class="typing" aria-label="Sol is looking"><i></i><i></i><i></i></span>`);
    try {
      const r = await analyse(await readPhoto(file));
      wait.innerHTML = esc(r.says);
      speak(...(chat.last = [r.says, r.voice]));
      bubble(dots(r.palette.map(hex => ({hex}))));
      r.products.slice(0, 3).forEach(p => log.insertAdjacentHTML("beforeend", pick(p)));
      bubble(`My confidence is ${esc(r.confidence.toLowerCase())}, because light changes how skin looks in a photo. In <a href="/colours">the colour studio</a> you can mark something white for a truer reading.`);
      chat.history.push({role: "sol", text: `Your colour season looks like ${r.season}, with a ${r.undertone.toLowerCase()} undertone.`});
      chips(["What would suit my colours?", "A cocktail evening", "A friend’s wedding"]);
    } catch (err) { wait.textContent = err.message; }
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
  state.greeting = config?.greeting;
  showUser();
  showBag(bag?.count || 0);
  await render();
})();
