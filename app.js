// Lahza — oddiy rasm almashish ilovasi (frontend, localStorage bilan)
const ME = { username: "men", name: "Mening profilim", bio: "Lahzalarni ulashaman ✨" };
const USERS = ["aziza", "bekzod", "dilnoza", "jasur", "malika", "otabek", "sardor"];
const STORE_KEY = "lahza-state-v1";

// ---------- Yordamchi funksiyalar ----------
const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const hue = (str) => [...str].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
const avatar = (u, cls = "") =>
  `<span class="avatar ${cls}" style="background:linear-gradient(135deg,hsl(${hue(u)} 75% 55%),hsl(${(hue(u) + 60) % 360} 75% 45%))">${esc(u[0].toUpperCase())}</span>`;

function timeAgo(t) {
  const s = Math.floor((Date.now() - t) / 1000);
  if (s < 60) return "hozir";
  if (s < 3600) return Math.floor(s / 60) + " daq";
  if (s < 86400) return Math.floor(s / 3600) + " soat";
  return Math.floor(s / 86400) + " kun";
}

// Namuna rasmlarini canvasda chizish (tashqi rasm kerak emas)
function makeArt(seed, w = 600, h = 600) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const g = c.getContext("2d");
  let x = seed * 9301 + 49297;
  const rnd = () => ((x = (x * 9301 + 49297) % 233280) / 233280);
  const h1 = Math.floor(rnd() * 360), h2 = (h1 + 40 + rnd() * 120) % 360;
  const grad = g.createLinearGradient(0, 0, w, h);
  grad.addColorStop(0, `hsl(${h1} 70% 60%)`);
  grad.addColorStop(1, `hsl(${h2} 70% 35%)`);
  g.fillStyle = grad; g.fillRect(0, 0, w, h);
  // quyosh
  g.fillStyle = `hsla(${(h1 + 180) % 360} 90% 75% / .9)`;
  g.beginPath(); g.arc(w * (0.2 + rnd() * 0.6), h * (0.2 + rnd() * 0.25), 40 + rnd() * 60, 0, Math.PI * 2); g.fill();
  // tog'lar
  for (let layer = 0; layer < 3; layer++) {
    g.fillStyle = `hsla(${h2} 40% ${30 - layer * 8}% / .85)`;
    g.beginPath(); g.moveTo(0, h);
    let y = h * (0.55 + layer * 0.12);
    for (let px = 0; px <= w; px += w / 8) { y += (rnd() - 0.5) * 80; g.lineTo(px, y); }
    g.lineTo(w, h); g.closePath(); g.fill();
  }
  return c.toDataURL("image/jpeg", 0.8);
}

// Yuklangan rasmni kichraytirish (localStorage sig'ishi uchun)
function resizeImage(file, max = 1080) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const k = Math.min(1, max / Math.max(img.width, img.height));
      const c = document.createElement("canvas");
      c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(img.src);
      resolve(c.toDataURL("image/jpeg", 0.82));
    };
    img.onerror = reject;
    img.src = URL.createObjectURL(file);
  });
}

// ---------- Holat ----------
const CAPTIONS = [
  "Bugungi quyosh botishi 🌅", "Tog'lar chaqiryapti ⛰️", "Dam olish kuni 😌",
  "Ranglar o'yini 🎨", "Yangi sarguzasht boshlandi", "Shunchaki chiroyli ✨",
  "Kechki sayr", "Tabiat — eng yaxshi rassom",
];
const seedPosts = () =>
  Array.from({ length: 10 }, (_, i) => ({
    id: "s" + i,
    user: USERS[i % USERS.length],
    art: i + 1,
    caption: CAPTIONS[i % CAPTIONS.length],
    likes: 12 + ((i * 37) % 300),
    liked: false,
    saved: false,
    comments: i % 3 === 0 ? [{ user: USERS[(i + 2) % USERS.length], text: "Juda zo'r! 🔥" }] : [],
    time: Date.now() - (i + 1) * 3600 * 1000 * (1 + (i % 5)),
  }));

function load() {
  try {
    const s = JSON.parse(localStorage.getItem(STORE_KEY));
    if (s && Array.isArray(s.posts)) return s;
  } catch {}
  return { posts: seedPosts(), seenStories: [], following: USERS.slice(0, 4) };
}
const state = load();
function save() {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); }
  catch { alert("Xotira to'ldi — eski postlarni o'chiring."); }
}

const artCache = {};
const imgOf = (p) => p.img || (artCache[p.art] ||= makeArt(p.art));

// ---------- Ko'rinishlar ----------
let route = "feed";
const view = $("#view");

function render() {
  document.querySelectorAll("[data-route]").forEach((b) => b.classList.toggle("active", b.dataset.route === route));
  if (route === "feed") renderFeed();
  else if (route === "explore") renderExplore();
  else if (route === "profile") renderProfile();
  window.scrollTo(0, 0);
}

function postHTML(p) {
  const comments = p.comments;
  const shown = p.open ? comments : comments.slice(-1);
  return `
  <article class="post" data-id="${p.id}">
    <div class="post-head">${avatar(p.user)}<span>${esc(p.user)}</span><span class="time">${timeAgo(p.time)}</span>
      ${p.user === ME.username ? `<button class="icon-btn" data-act="delete" aria-label="O'chirish" style="font-size:18px">🗑</button>` : ""}
    </div>
    <div class="img-wrap"><img class="post-img" src="${imgOf(p)}" alt="${esc(p.caption)}" data-act="dbl"></div>
    <div class="post-actions">
      <button class="icon-btn ${p.liked ? "liked" : ""}" data-act="like" aria-label="Yoqdi">${p.liked ? "♥" : "♡"}</button>
      <button class="icon-btn" data-act="focus" aria-label="Izoh">💬</button>
      <button class="icon-btn" data-act="share" aria-label="Ulashish">↗</button>
      <button class="icon-btn save" data-act="save" aria-label="Saqlash">${p.saved ? "★" : "☆"}</button>
    </div>
    <div class="post-body">
      <div class="likes">${p.likes.toLocaleString()} ta yoqtirish</div>
      ${p.caption ? `<p><b>${esc(p.user)}</b>${esc(p.caption)}</p>` : ""}
      ${comments.length > 1 && !p.open ? `<button class="comments-toggle" data-act="more">Barcha ${comments.length} ta izohni ko'rish</button>` : ""}
      ${shown.map((c) => `<p><b>${esc(c.user)}</b>${esc(c.text)}</p>`).join("")}
    </div>
    <form class="comment-form" data-act="comment">
      <input placeholder="Izoh qo'shing..." maxlength="300"><button disabled>Yuborish</button>
    </form>
  </article>`;
}

function renderFeed() {
  const storyUsers = [...new Set(state.posts.map((p) => p.user))].slice(0, 8);
  view.innerHTML = `
    <div class="stories">
      ${storyUsers.map((u) => `
        <button class="story ${state.seenStories.includes(u) ? "seen" : ""}" data-story="${esc(u)}">
          <div class="ring">${avatar(u)}</div><span>${esc(u === ME.username ? "Sizning" : u)}</span>
        </button>`).join("")}
    </div>
    ${[...state.posts].sort((a, b) => b.time - a.time).map(postHTML).join("")}`;
}

function renderExplore(q = "") {
  const term = q.trim().toLowerCase();
  const list = state.posts.filter((p) => !term || p.user.includes(term) || p.caption.toLowerCase().includes(term));
  view.innerHTML = `
    <input class="search" type="search" placeholder="Qidirish..." value="${esc(q)}">
    ${list.length ? `<div class="grid">${list.map((p) => `<img src="${imgOf(p)}" alt="" data-open="${p.id}">`).join("")}</div>`
      : `<div class="empty">Hech narsa topilmadi</div>`}`;
  const input = $(".search", view);
  input.addEventListener("input", () => { renderExplore(input.value); const i = $(".search", view); i.focus(); i.setSelectionRange(i.value.length, i.value.length); });
}

function renderProfile() {
  const mine = state.posts.filter((p) => p.user === ME.username).sort((a, b) => b.time - a.time);
  const likes = mine.reduce((s, p) => s + p.likes, 0);
  view.innerHTML = `
    <div class="profile-head">${avatar(ME.username)}
      <div class="stats">
        <div><b>${mine.length}</b>post</div>
        <div><b>${likes}</b>yoqtirish</div>
        <div><b>${state.following.length}</b>obuna</div>
      </div>
    </div>
    <div class="bio"><div class="name">${esc(ME.name)}</div>${esc(ME.bio)}</div>
    ${mine.length ? `<div class="grid">${mine.map((p) => `<img src="${imgOf(p)}" alt="" data-open="${p.id}">`).join("")}</div>`
      : `<div class="empty">Hali post yo'q.<br>Yuqoridagi ＋ tugmasi bilan birinchi rasmingizni ulashing!</div>`}`;
}

// ---------- Hodisalar ----------
const find = (el) => state.posts.find((p) => p.id === el.closest(".post")?.dataset.id);
function rerenderPost(p) {
  const el = view.querySelector(`.post[data-id="${p.id}"]`);
  if (el) el.outerHTML = postHTML(p);
}
function toggleLike(p, forceOn = false) {
  if (forceOn && p.liked) return;
  p.liked = !p.liked;
  p.likes += p.liked ? 1 : -1;
  save();
}

view.addEventListener("click", async (e) => {
  const story = e.target.closest("[data-story]");
  if (story) return openStory(story.dataset.story);
  const open = e.target.closest("[data-open]");
  if (open) {
    const p = state.posts.find((x) => x.id === open.dataset.open);
    route = "feed"; render();
    view.querySelector(`.post[data-id="${p.id}"]`)?.scrollIntoView({ block: "start" });
    window.scrollBy(0, -56);
    return;
  }
  const btn = e.target.closest("[data-act]");
  if (!btn || btn.tagName === "FORM") return;
  const p = find(btn); if (!p) return;
  switch (btn.dataset.act) {
    case "like": toggleLike(p); break;
    case "save": p.saved = !p.saved; save(); break;
    case "more": p.open = true; break;
    case "focus": return btn.closest(".post").querySelector(".comment-form input").focus();
    case "share":
      try { await navigator.clipboard.writeText(`${p.user}: ${p.caption}`); btn.textContent = "✓"; setTimeout(() => (btn.textContent = "↗"), 1200); } catch {}
      return;
    case "delete":
      if (!confirm("Postni o'chirasizmi?")) return;
      state.posts = state.posts.filter((x) => x.id !== p.id); save(); return render();
    default: return;
  }
  rerenderPost(p);
});

// Ikki marta bosib yoqtirish
view.addEventListener("dblclick", (e) => {
  if (e.target.dataset.act !== "dbl") return;
  const p = find(e.target);
  const wrap = e.target.parentElement;
  const heart = document.createElement("div");
  heart.className = "heart-pop"; heart.textContent = "♥";
  wrap.appendChild(heart);
  setTimeout(() => heart.remove(), 800);
  if (!p.liked) {
    toggleLike(p, true);
    const btn = wrap.closest(".post").querySelector('[data-act="like"]');
    btn.classList.add("liked"); btn.textContent = "♥";
    wrap.closest(".post").querySelector(".likes").textContent = `${p.likes.toLocaleString()} ta yoqtirish`;
  }
});

view.addEventListener("input", (e) => {
  const form = e.target.closest(".comment-form");
  if (form) form.querySelector("button").disabled = !e.target.value.trim();
});
view.addEventListener("submit", (e) => {
  const form = e.target.closest(".comment-form"); if (!form) return;
  e.preventDefault();
  const input = form.querySelector("input");
  const text = input.value.trim(); if (!text) return;
  const p = find(form);
  p.comments.push({ user: ME.username, text });
  p.open = true; save(); rerenderPost(p);
});

document.querySelectorAll("[data-route]").forEach((b) => b.addEventListener("click", () => { route = b.dataset.route; render(); }));

// ---------- Yuklash ----------
const dlg = $("#uploadDialog"), fileInput = $("#fileInput"), preview = $("#preview");
let pending = null;
function openUpload() { $("#uploadForm").reset(); preview.hidden = true; $("#dropText").hidden = false; pending = null; dlg.showModal(); }
$("#openUpload").onclick = openUpload;
$("#openUpload2").onclick = openUpload;
$("#cancelUpload").onclick = () => dlg.close();
fileInput.addEventListener("change", async () => {
  const f = fileInput.files[0]; if (!f) return;
  pending = await resizeImage(f);
  preview.src = pending; preview.hidden = false; $("#dropText").hidden = true;
});
$("#uploadForm").addEventListener("submit", (e) => {
  if (!pending) { e.preventDefault(); return; }
  state.posts.push({
    id: "u" + Date.now(), user: ME.username, img: pending,
    caption: $("#captionInput").value.trim(), likes: 0, liked: false, saved: false, comments: [], time: Date.now(),
  });
  save(); route = "feed"; render();
});

// ---------- Hikoyalar (stories) ----------
const storyDlg = $("#storyDialog");
let storyTimer;
function openStory(u) {
  const p = state.posts.filter((x) => x.user === u).sort((a, b) => b.time - a.time)[0];
  $("#storyView").innerHTML = `<img src="${imgOf(p)}" alt=""><div class="bar"><i></i></div><div class="who">${avatar(u)}${esc(u)}</div>`;
  storyDlg.showModal();
  if (!state.seenStories.includes(u)) { state.seenStories.push(u); save(); }
  clearTimeout(storyTimer);
  storyTimer = setTimeout(() => storyDlg.close(), 4000);
}
storyDlg.addEventListener("click", () => storyDlg.close());
storyDlg.addEventListener("close", () => { clearTimeout(storyTimer); if (route === "feed") renderFeed(); });

render();
