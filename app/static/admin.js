"use strict";
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const money = n => new Intl.NumberFormat("en-IN", {style: "currency", currency: "INR", maximumFractionDigits: 0}).format(n);
const short = n => n >= 1e7 ? `₹${+(n / 1e7).toFixed(1)}Cr` : n >= 1e5 ? `₹${+(n / 1e5).toFixed(1)}L` : n >= 1e3 ? `₹${+(n / 1e3).toFixed(1)}K` : `₹${n}`;
const main = $("#main"), editor = $("#editor");
let shop = null, span = 30, redraw = null, tour = false; // the tour reads made-up orders and cannot save

async function api(path, options = {}) {
  if (tour && options.method) throw new Error("This is a view-only tour, so nothing was changed.");
  const {json, ...rest} = options;
  if (json) Object.assign(rest, {body: JSON.stringify(json), headers: {"Content-Type": "application/json"}});
  let r;
  try { r = await fetch((tour ? "/api/demo" : "/api/admin") + path, rest); }
  catch { throw new Error("The connection was lost. Please check your internet and try again."); }
  const data = r.status === 204 ? null : await r.json().catch(() => null);
  if (r.ok) return data;
  if (r.status === 401 && path !== "/login") { editor.close(); signIn("Your session has ended. Please sign in again."); }
  const d = data?.detail;
  throw new Error(Array.isArray(d) ? `Please check the ${d[0].loc.at(-1)}. ${d[0].msg.replace("Value error, ", "")}` : d || "Something went wrong. Please try again.");
}
let timer;
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").classList.add("on");
  clearTimeout(timer);
  timer = setTimeout(() => $("#toast").classList.remove("on"), 3200);
}

const lookAround = `<p class="quiet">Visiting the project? See every page with made-up orders, no password needed.</p><button type="button" class="line" id="look">Take the view-only tour</button>`;
function startTour() {
  tour = true;
  $("#tour").hidden = false;
  $("#out").textContent = "Leave tour";
  return show(first);
}
function signIn(note = "") {
  tour = false;
  $("#tour").hidden = $("#tabs").hidden = true;
  $("#out").textContent = "Sign out";
  redraw = null;
  main.innerHTML = `<form class="signin"><h1>Sign in</h1><p class="quiet">${esc(note || "Sales, inventory, orders and settings in one place.")}</p>
    <input type="text" value="Bellevoix owner" autocomplete="username" hidden>
    <label for="password">Admin password<input id="password" type="password" autocomplete="current-password" required autofocus></label>
    <div class="ticked"><label><input type="checkbox" id="see"> Show password</label><label><input type="checkbox" id="stay"> Keep me signed in for 30 days</label></div>
    <p class="error" role="alert"></p><button class="gold">Sign in</button>${lookAround}</form>`;
  $("#look").onclick = startTour;
  $("#see").onchange = e => { $("#password").type = e.target.checked ? "text" : "password"; };
  $("form", main).onsubmit = async e => {
    e.preventDefault();
    $(".gold", main).disabled = true;
    try { await api("/login", {method: "POST", json: {password: $("#password").value.trim(), stay: $("#stay").checked}}); await show(first); }
    catch (err) { $(".error", main).textContent = err.message; $(".gold", main).disabled = false; }
  };
}
const tabs = {dashboard, inventory, orders, settings};
const first = location.pathname === "/settings" ? "settings" : "dashboard";
let saved = null; // the theme in use, while another is being tried on
async function show(tab) {
  if (saved) { document.documentElement.dataset.theme = saved; saved = null; }
  $("#tabs").hidden = false;
  redraw = null;
  $$("[data-tab]").forEach(b => b.dataset.tab === tab ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  try { await tabs[tab](); }
  catch (err) { if (!$("#password")) main.innerHTML = `<p class="error" role="alert">${esc(err.message)}</p>`; }
}
$$("[data-tab]").forEach(b => b.onclick = () => show(b.dataset.tab));
$("#owner").onclick = () => signIn();
$("#out").onclick = async () => { if (tour) return signIn(); await api("/logout", {method: "POST"}).catch(() => {}); signIn("You have signed out."); };
addEventListener("resize", () => redraw?.());

/* ---------- dashboard ---------- */
async function dashboard() {
  const s = await api("/sales?days=" + span);
  const change = (now, before) => before ? `${now >= before ? "Up" : "Down"} ${Math.abs(Math.round((now - before) / before * 100))}% on the ${span} days before` : "No orders in the period before";
  const rows = (list, value, label) => { const top = Math.max(...list.map(value)); return `<div class="rows">${list.map(x => `<div><span>${esc(x.name)}</span><span>${label(x)}</span><i style="--w:${value(x) / top * 100}%"></i></div>`).join("")}</div>`; };
  const none = `<p class="quiet">Nothing has been sold in this period yet.</p>`;
  main.innerHTML = `<div class="bar"><div><h1>Dashboard</h1><p class="quiet">Figures come from demonstration orders. Cancelled orders are not counted as sales.</p></div>
      <div class="span" role="group" aria-label="Period">${[7, 30, 90].map(d => `<button data-span="${d}" aria-pressed="${d === span}">${d} days</button>`).join("")}</div></div>
    <div class="stats"><div>Orders<b>${s.orders}</b><span class="quiet">${change(s.orders, s.before.orders)}</span></div>
      <div>Sales<b>${short(s.sales)}</b><span class="quiet">${change(s.sales, s.before.sales)}</span></div>
      <div>Average order<b>${short(s.orders ? Math.round(s.sales / s.orders) : 0)}</b><span class="quiet">${s.items} ${s.items === 1 ? "piece" : "pieces"} sold</span></div>
      <div>All-time orders<b>${s.all_orders}</b><span class="quiet">${s.cancelled} cancelled in this period</span></div></div>
    <div class="charts"><section><h2>Sales by day</h2><div class="plot"></div>
        <details><summary><span>See the numbers</span></summary><div><table><thead><tr><th>Day</th><th>Orders</th><th>Sales</th></tr></thead><tbody>${s.daily.filter(d => d.orders).map(d => `<tr><td>${day(d.date)}</td><td>${d.orders}</td><td>${money(d.sales)}</td></tr>`).join("") || `<tr><td colspan="3">No orders</td></tr>`}</tbody></table></div></details></section>
      <section><h2>Best sellers, by pieces sold</h2>${s.best.length ? rows(s.best, x => x.quantity, x => `${x.quantity} · ${short(x.sales)}`) : none}</section>
      <section><h2>Sales by category</h2>${s.categories.length ? rows(s.categories, x => x.sales, x => short(x.sales)) : none}
        <h2 style="margin-top:26px">Running low</h2>${s.low.length ? `<p>${s.low.map(x => `${esc(x.name)}: <b class="low">${x.stock ? x.stock + " left" : "sold out"}</b>`).join("<br>")}</p>` : `<p class="quiet">Every piece has at least 3 in stock.</p>`}</section></div>`;
  $$("[data-span]").forEach(b => b.onclick = () => { span = +b.dataset.span; show("dashboard"); });
  redraw = () => columns($(".plot"), s.daily);
  redraw();
}
const day = iso => new Date(iso + "T00:00:00").toLocaleDateString("en-IN", {day: "numeric", month: "short"});
function columns(box, data) {
  const W = box.clientWidth, H = box.clientHeight, left = 54, bottom = 28, top = 10, high = Math.max(...data.map(d => d.sales), 1);
  const power = 10 ** Math.floor(Math.log10(high)), tick = [.25, .5, 1, 2, 2.5].map(x => x * power).find(x => high / x <= 4) || power * 2.5;
  const max = Math.max(tick, Math.ceil(high / tick) * tick), y = v => top + (H - top - bottom) * (1 - v / max);
  const slot = (W - left) / data.length, w = Math.min(26, Math.max(2, slot - 3)), every = Math.ceil(data.length / Math.max(2, Math.floor((W - left) / 74)));
  const grid = Array.from({length: Math.round(max / tick) + 1}, (_, i) => i * tick).map(v => `<line x1="${left}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="#ffffff${v ? "1f" : "66"}"/><text x="${left - 8}" y="${y(v) + 4}" text-anchor="end">${short(v)}</text>`).join("");
  const bars = data.map((d, i) => {
    const x = left + slot * i + (slot - w) / 2, h = H - bottom - y(d.sales), r = Math.min(4, h, w / 2);
    return `<rect class="hit" data-i="${i}" x="${left + slot * i}" y="${top}" width="${slot}" height="${H - top - bottom}" ${d.orders ? `tabindex="0" role="img" aria-label="${day(d.date)}: ${d.orders} orders, ${money(d.sales)}"` : ""}/>
      ${d.sales ? `<path class="col" pointer-events="none" d="M${x},${H - bottom}v${-(h - r)}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}v${h - r}z"/>` : `<path class="col"/>`}
      ${i % every === 0 ? `<text x="${left + slot * (i + .5)}" y="${H - 6}" text-anchor="middle">${day(d.date)}</text>` : ""}`;
  }).join("");
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" aria-label="Sales by day">${grid}${bars}</svg><div class="tip" hidden></div>`;
  const tip = $(".tip", box);
  const tell = e => {
    const i = e.target.dataset?.i;
    tip.hidden = i === undefined;
    if (tip.hidden) return;
    const d = data[i];
    tip.innerHTML = `<b>${money(d.sales)}</b><br>${d.orders} ${d.orders === 1 ? "order" : "orders"}, ${day(d.date)}`;
    tip.style.left = Math.max(70, Math.min(W - 70, left + slot * (+i + .5))) + "px";
    tip.style.top = Math.max(52, y(d.sales) - 8) + "px";
  };
  box.onpointermove = tell;
  box.onpointerleave = () => { tip.hidden = true; };
  box.onfocusin = tell;
  box.onfocusout = () => { tip.hidden = true; };
}

/* ---------- inventory ---------- */
async function inventory() {
  shop = await api("/pieces");
  main.innerHTML = `<div class="bar"><div><h1>Inventory</h1><p class="quiet" id="tally"></p></div><button class="gold" id="new">Add a piece</button></div>
    <div class="bar"><label for="search" class="quiet">Search<input id="search" type="search" placeholder="Name, colour or category"></label><p class="quiet">Change a price or stock number and press Enter. The shop updates straight away.</p></div>
    <table class="stock"><thead><tr><th>Photo</th><th>Piece</th><th>Price (₹)</th><th>Stock</th><th>Actions</th></tr></thead><tbody></tbody></table>`;
  const draw = () => {
    const words = $("#search").value.trim().toLowerCase(), list = shop.pieces;
    $("#tally").textContent = `${list.length} pieces, ${list.filter(p => p.hidden).length} hidden, ${list.filter(p => !p.hidden && p.stock < shop.low).length} running low`;
    $("tbody").innerHTML = list.filter(p => `${p.name} ${p.colour} ${p.category}`.toLowerCase().includes(words)).map(p => `
      <tr data-id="${esc(p.id)}" class="${p.hidden ? "off" : ""}"><td><img src="${esc(p.image)}" alt="" loading="lazy"></td><td class="name"><b>${esc(p.name)}</b><br><span class="quiet">${esc(p.category)}, ${esc(p.colour)}${p.hidden ? ", hidden" : ""}</span></td>
      <td data-label="Price (₹)"><input type="number" min="1" step="1" value="${p.price}" data-field="price" aria-label="Price of ${esc(p.name)}"></td>
      <td data-label="Stock"><input type="number" min="0" step="1" value="${p.stock}" data-field="stock" class="${p.stock < shop.low ? "low" : ""}" aria-label="Stock of ${esc(p.name)}"></td>
      <td class="acts"><button class="text" data-edit>Edit</button><button class="text" data-hide>${p.hidden ? "Show" : "Hide"}</button></td></tr>`).join("") || `<tr><td colspan="5">Nothing matches that search.</td></tr>`;
  };
  const change = async (id, json, done) => {
    const at = shop.pieces.findIndex(p => p.id === id);
    try { shop.pieces[at] = await api("/pieces/" + id, {method: "PATCH", json}); toast(done(shop.pieces[at])); }
    catch (err) { toast(err.message); }
    if ($("#tally")) draw();
  };
  $("#search").oninput = draw;
  $("#new").onclick = () => edit(null);
  $("tbody").onchange = e => {
    const id = e.target.closest("tr").dataset.id, field = e.target.dataset.field;
    change(id, {[field]: e.target.value === "" ? null : Number(e.target.value)}, p => `${p.name}: ${field === "price" ? money(p.price) : p.stock + " in stock"}, saved`);
  };
  $("tbody").onclick = e => {
    const row = e.target.closest("tr"), p = row && shop.pieces.find(p => p.id === row.dataset.id);
    if (e.target.matches("[data-edit]")) edit(p);
    if (e.target.matches("[data-hide]")) change(p.id, {hidden: !p.hidden}, n => n.hidden ? `${n.name} is hidden from the shop` : `${n.name} is back in the shop`);
  };
  draw();
}

/* Large phone photos are made smaller here first, so uploads are quick. */
async function shrink(file) {
  let picture;
  try { picture = await createImageBitmap(file, {imageOrientation: "from-image"}); }
  catch { throw new Error("This file couldn’t be opened. Please use a JPG, PNG or WebP photo."); }
  const scale = Math.min(1, 1600 / Math.max(picture.width, picture.height)), c = document.createElement("canvas");
  c.width = Math.round(picture.width * scale);
  c.height = Math.round(picture.height * scale);
  const pen = c.getContext("2d");
  pen.fillStyle = "#fff";
  pen.fillRect(0, 0, c.width, c.height);
  pen.drawImage(picture, 0, 0, c.width, c.height);
  return new Promise(done => c.toBlob(done, "image/jpeg", .92));
}
function edit(p) {
  const v = p || {name: "", category: "Gowns", colour: "", hex: "#3E2557", price: "", stock: 5, occasions: [], sizes: ["XS", "S", "M", "L", "XL"], description: "", image: "", hidden: false};
  const sizes = [...new Set(["XS", "S", "M", "L", "XL", "XXL", "Free Size", "One Size", ...v.sizes])];
  const ticks = (name, list, on) => `<div class="ticks">${list.map(x => `<label><input type="checkbox" name="${name}" value="${esc(x)}" ${on.includes(x) ? "checked" : ""}><span>${esc(x[0].toUpperCase() + x.slice(1))}</span></label>`).join("")}</div>`;
  let image = v.image;
  editor.innerHTML = `<div class="bar" style="margin:0"><h2 id="editor-title">${p ? "Edit piece" : "Add a piece"}</h2><button class="text" id="shut">Close</button></div><form novalidate>
    <div class="shot"><div id="shot"></div><input type="file" id="file" accept="image/*" hidden><button type="button" class="line" id="choose">${image ? "Change photo" : "Choose a photo"}</button><p class="quiet">Upright photos look best. Only use pictures you have the right to use.</p></div>
    <div class="details"><label>Name<input name="name" required minlength="3" maxlength="100" value="${esc(v.name)}"></label>
      <div class="pair"><label>Price in rupees<input name="price" type="number" required min="1" max="10000000" step="1" value="${v.price}"></label><label>Stock<input name="stock" type="number" required min="0" max="9999" step="1" value="${v.stock}"></label></div>
      <div class="pair"><label>Category<select name="category">${shop.categories.map(c => `<option ${c === v.category ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></label>
      <label>Colour name<input name="colour" required minlength="2" maxlength="30" list="colours" value="${esc(v.colour)}"></label><label>Colour shade<input name="hex" type="color" value="${v.hex.toLowerCase()}"></label></div>
      <datalist id="colours">${Object.keys(shop.colours).map(c => `<option>${esc(c)}</option>`).join("")}</datalist>
      <label>Description<textarea name="description" rows="3" required minlength="10" maxlength="600">${esc(v.description)}</textarea></label>
      <fieldset><legend>Sizes</legend>${ticks("sizes", sizes, v.sizes)}</fieldset><fieldset><legend>Occasions (Sol uses these to recommend it)</legend>${ticks("occasions", shop.occasions, v.occasions)}</fieldset></div>
    <div class="wide"><p class="error" role="alert"></p><div class="row" style="margin-top:12px"><button class="gold">${p ? "Save changes" : "Add to the shop"}</button>${p && !p.built_in ? `<button type="button" class="text" id="remove">Delete this piece</button>` : ""}</div></div></form>`;
  const form = $("form", editor), error = $(".error", editor), save = $(".gold", editor);
  const preview = () => { $("#shot").innerHTML = image ? `<img src="${esc(image)}" alt="Photo of this piece">` : `<div class="empty">No photo yet</div>`; };
  preview();
  $("#shut").onclick = () => editor.close();
  $("#choose").onclick = () => $("#file").click();
  $("#file").onchange = async e => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    save.disabled = true;
    error.textContent = "";
    $("#choose").textContent = "Uploading";
    try { image = (await api("/photos", {method: "POST", body: await shrink(file), headers: {"Content-Type": "image/jpeg"}})).image; preview(); }
    catch (err) { error.textContent = err.message; }
    $("#choose").textContent = image ? "Change photo" : "Choose a photo";
    save.disabled = false;
  };
  const colour = form.elements.colour;
  colour.onchange = () => { const known = Object.entries(shop.colours).find(([n]) => n.toLowerCase() === colour.value.trim().toLowerCase()); if (known) form.elements.hex.value = known[1].toLowerCase(); };
  form.onsubmit = async e => {
    e.preventDefault();
    const wrong = $$("input,textarea", form).find(i => !i.checkValidity());
    if (wrong) return wrong.reportValidity();
    const f = new FormData(form), text = k => f.get(k).trim();
    const now = {name: text("name"), category: f.get("category"), colour: text("colour"), hex: f.get("hex").toUpperCase(), price: +f.get("price"), stock: +f.get("stock"),
      description: text("description"), sizes: f.getAll("sizes"), occasions: f.getAll("occasions"), image};
    if (!image) return error.textContent = "Please choose a photo.";
    if (!now.sizes.length) return error.textContent = "Please choose at least one size.";
    if (!now.occasions.length) return error.textContent = "Please choose at least one occasion.";
    const plain = x => Array.isArray(x) ? [...x].sort().join() : String(x);
    const json = p ? Object.fromEntries(Object.entries(now).filter(([k, x]) => plain(x) !== plain(k === "hex" ? p.hex.toUpperCase() : p[k]))) : now;
    save.disabled = true;
    try {
      const saved = p ? await api("/pieces/" + p.id, {method: "PATCH", json}) : await api("/pieces", {method: "POST", json});
      editor.close();
      toast(p ? `${saved.name} saved` : `${saved.name} is now in the shop`);
      await inventory();
    } catch (err) { error.textContent = err.message; save.disabled = false; }
  };
  if ($("#remove")) $("#remove").onclick = async e => {
    if (!e.target.dataset.sure) { e.target.dataset.sure = 1; e.target.textContent = "Press again to delete it for good"; return; }
    try { await api("/pieces/" + p.id, {method: "DELETE"}); editor.close(); toast(`${p.name} deleted`); await inventory(); }
    catch (err) { error.textContent = err.message; }
  };
  editor.showModal();
}

/* ---------- orders ---------- */
async function orders() {
  const {orders: list, steps} = await api("/orders");
  main.innerHTML = `<div class="bar"><div><h1>Orders</h1><p class="quiet">${list.length ? `The latest ${list.length}` : "No orders yet"}. These are demonstration orders: no payment is taken.</p></div></div>
    ${list.map(o => `<article class="ticket"><div><h2>${esc(o.id)}</h2><p class="quiet">${new Date(o.created_at).toLocaleString("en-IN", {dateStyle: "medium", timeStyle: "short"})}</p><p><b>${money(o.total)}</b></p>
      <p>${o.items.map(i => `${esc(i.name)}, ${esc(i.size)} × ${i.quantity}`).join("<br>")}</p></div>
      <div><p><b>${esc(o.recipient)}</b><br>${esc(o.phone)}<br>${esc(o.email)}</p><p>${esc(o.address)}</p><p class="quiet">${o.delivery === "express" ? "Express" : "Standard"} delivery</p></div>
      <div>${o.status === "Cancelled" ? "<b>Cancelled</b>" : `<label>Status<select data-order="${esc(o.id)}">${steps.map(s => `<option ${s === o.status ? "selected" : ""}>${s}</option>`).join("")}</select></label>`}</div></article>`).join("")}`;
  $$("[data-order]").forEach(s => s.onchange = async () => {
    try { await api("/orders/" + s.dataset.order, {method: "PATCH", json: {status: s.value}}); toast(`${s.dataset.order} is now ${s.value.toLowerCase()}`); }
    catch (err) { toast(err.message); show("orders"); }
  });
}

/* ---------- settings ---------- */
async function settings() {
  const {values, defaults, themes, own_password: own} = await api("/settings");
  saved = values.theme;
  const words = (name, label, max) => `<label>${label}<input name="${name}" maxlength="${max}" value="${esc(values[name])}" required></label>`;
  main.innerHTML = `<div class="bar"><div><h1>Settings</h1><p class="quiet">Changes show on the shop as soon as you save them.</p></div></div>
    <div class="settings"><form id="site">
      <fieldset><legend>Theme</legend><div class="themes">${themes.map(t => `<label><input type="radio" name="theme" value="${t.id}" ${t.id === values.theme ? "checked" : ""}><span>
        <i style="background:linear-gradient(90deg,${t.colours[0]} 45%,${t.colours[1]} 45% 80%,${t.colours[2]} 80%)"></i>${esc(t.name)}</span></label>`).join("")}</div>
        <p class="quiet">Tap one to try it on this page. The opening film keeps its own purple set.</p></fieldset>
      <fieldset><legend>Opening words</legend>${words("headline", "Headline", 48)}${words("tagline", "Line under it", 90)}</fieldset>
      <fieldset><legend>Contact, at the foot of every page</legend><label>Email<input name="contact_email" type="email" maxlength="254" value="${esc(values.contact_email)}" required></label>
        ${words("contact_title", "Heading", 60)}${words("contact_text", "Words before the email", 140)}</fieldset>
      <p class="error" role="alert"></p><div class="row"><button class="gold">Save settings</button><button type="button" class="text" id="reset">Fill in the original settings</button></div></form>
    ${tour ? "" : `<form id="secret"><fieldset><legend>Admin password</legend>
      <p class="quiet">${own ? "You are using your own password." : "You are using the first password, from Render. Choose one you will remember."} Changing it signs out your other devices.</p>
      <input type="text" value="Bellevoix owner" autocomplete="username" hidden>
      <label>Current password<input name="current" type="password" autocomplete="current-password" required></label>
      <label>New password, at least 12 characters<input name="new" type="password" autocomplete="new-password" minlength="12" maxlength="200" required></label>
      <label>New password again<input name="again" type="password" autocomplete="new-password" required></label>
      <div class="ticked"><label><input type="checkbox" id="see"> Show passwords</label></div></fieldset>
      <p class="error" role="alert"></p><div class="row"><button class="gold">Change password</button></div>
      <p class="quiet">Forgotten it? Give ADMIN_PASSWORD a new value in Render and sign in with that.</p></form>`}</div>`;
  const site = $("#site"), secret = $("#secret");
  site.onchange = () => { document.documentElement.dataset.theme = site.theme.value; };
  $("#reset").onclick = () => { for (const [k, v] of Object.entries(defaults)) site[k].value = v; site.onchange(); toast("Original settings filled in. Press Save to use them."); };
  site.onsubmit = async e => {
    e.preventDefault();
    $(".error", site).textContent = "";
    $(".gold", site).disabled = true;
    try { saved = (await api("/settings", {method: "PUT", json: Object.fromEntries(new FormData(site))})).theme; toast("Settings saved"); }
    catch (err) { $(".error", site).textContent = err.message; }
    $(".gold", site).disabled = false;
  };
  if (!secret) return;
  $("#see").onchange = e => { $$("[autocomplete$=password]", secret).forEach(i => { i.type = e.target.checked ? "text" : "password"; }); };
  secret.onsubmit = async e => {
    e.preventDefault();
    const say = $(".error", secret), v = Object.fromEntries(new FormData(secret));
    say.textContent = v.new === v.again ? "" : "The two new passwords are not the same.";
    if (say.textContent) return;
    try { await api("/password", {method: "PUT", json: {current: v.current, new: v.new}}); await show("settings"); toast("Password changed"); }
    catch (err) { say.textContent = err.message; }
  };
}

(async () => {
  try {
    if (new URLSearchParams(location.search).has("tour")) return await startTour();
    const s = await api("/session");
    if (!s.open) main.innerHTML = `<div class="signin"><h1>The portal is closed</h1><p>To open it, set <b>ADMIN_PASSWORD</b> (12 characters or more) in the site’s settings, then reload this page.</p>${lookAround}</div>`, $("#look").onclick = startTour;
    else if (s.signed_in) await show(first);
    else signIn();
  } catch (err) { signIn(err.message); }
})();
