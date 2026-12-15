/* ส่วนที่ทุกหน้าใช้ร่วมกัน: ข้อมูลยา ไอคอน แถบบน/ท้าย ขนาดตัวอักษร เสียงอ่าน ยาของฉัน และการพาชมวิธีใช้ */
const LINE_URL = "https://line.me/R/ti/p/@752dppyy";
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------- ไอคอนเส้น ---------- */
const ICONS = {
  pill: '<path d="M10.5 3.5a5 5 0 0 1 7 7l-7 7a5 5 0 0 1-7-7z"/><path d="M7 7l7 7"/>',
  wind: '<path d="M3 8h11a3 3 0 1 0-3-3"/><path d="M3 12h15a3 3 0 1 1-3 3"/><path d="M3 16h7"/>',
  stomach: '<path d="M9 3v3.5A3.5 3.5 0 0 0 12.5 10H15a5 5 0 0 1 0 10h-3.5A6.5 6.5 0 0 1 5 13.5V12"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  tube: '<path d="M7 3h10l-1.2 12.5H8.2z"/><path d="M10 15.5V19a2 2 0 0 0 4 0v-3.5"/><path d="M7.6 7.5h8.8"/>',
  leaf: '<path d="M5 19C5 10 11 5 20 5c0 9-5 15-14 15"/><path d="M5 19l8-8"/>',
  heart: '<path d="M12 20s-8-4.8-8-10.4A4.4 4.4 0 0 1 12 7a4.4 4.4 0 0 1 8 2.6C20 15.2 12 20 12 20z"/>',
  moon: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
  drop: '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/>',
  camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
  speaker: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 9.5a3.5 3.5 0 0 1 0 5"/><path d="M19 7a7 7 0 0 1 0 10"/>',
  print: '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="8" rx="2"/><path d="M7 14h10v7H7z"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/>',
  phone: '<path d="M5 3h4l2 5-2.5 1.8a12 12 0 0 0 5.7 5.7L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  alert: '<path d="M12 3 2 20h20z"/><path d="M12 10v4"/><path d="M12 17h.01"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6"/><path d="M12 17h.01"/>',
  list: '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
  stop: '<path d="M5 5l14 14M19 5 5 19"/>',
  siren: '<path d="M6 18v-5a6 6 0 0 1 12 0v5"/><path d="M4 18h16v3H4z"/><path d="M12 3v2M4.5 6l1.4 1.4M19.5 6l-1.4 1.4"/>',
  sparkle: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4"/><path d="M12 9l1.2 1.8L15 12l-1.8 1.2L12 15l-1.2-1.8L9 12l1.8-1.2z"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4.5 4.5-6.5 8-6.5s7 2 8 6.5"/>',
  hand: '<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12"/><path d="M11 11V4.5a1.5 1.5 0 0 1 3 0V11"/><path d="M14 11V6.5a1.5 1.5 0 0 1 3 0V14a7 7 0 0 1-7 7 6 6 0 0 1-5-3l-2-4a1.5 1.5 0 0 1 2.6-1.5L8 15"/>',
};
const PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg>';
const PAUSE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/></svg>';
const CAT_ICON = { pain: "pill", cold: "wind", stomach: "stomach", "eye-mouth": "eye", skin: "tube",
                   vitamin: "leaf", chronic: "heart", mind: "moon", hygiene: "drop" };
/* สีแถบหมวด (ใช้ทั้งการ์ดและกล่อง 3D) */
const CAT_COLOR = { pain: "#2F5BD3", cold: "#0E7C86", stomach: "#3C7D22", "eye-mouth": "#0277BD", skin: "#C4511A",
                    vitamin: "#9A6B00", chronic: "#C42B2B", mind: "#6A3FC4", hygiene: "#00838F" };
/* ภาพเงาของรูปแบบยา (ใช้ในปุ่มเลือกตามหน้าตายา และการ์ดยาที่ไม่มีรูป) */
const FORM_ICON = {
  tablet: '<rect x="8" y="14" width="32" height="20" rx="4" fill="#fff" stroke="currentColor" stroke-width="2.4"/><circle cx="16" cy="21" r="3.2" fill="currentColor" opacity=".9"/><circle cx="24" cy="21" r="3.2" fill="currentColor" opacity=".9"/><circle cx="32" cy="21" r="3.2" fill="currentColor" opacity=".9"/><circle cx="16" cy="28.5" r="3.2" fill="currentColor" opacity=".9"/><circle cx="24" cy="28.5" r="3.2" fill="currentColor" opacity=".9"/><circle cx="32" cy="28.5" r="3.2" fill="currentColor" opacity=".9"/>',
  capsule: '<g transform="rotate(-35 24 24)"><rect x="9" y="17" width="30" height="14" rx="7" fill="#fff" stroke="currentColor" stroke-width="2.4"/><path d="M24 17h8a7 7 0 0 1 0 14h-8z" fill="currentColor"/></g>',
  liquid: '<path d="M20 6h8v5l4 4v25a2 2 0 0 1-2 2H18a2 2 0 0 1-2-2V15l4-4z" fill="#fff" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><rect x="19" y="4" width="10" height="6" rx="1.5" fill="currentColor"/><rect x="16" y="22" width="16" height="11" fill="currentColor" opacity=".9"/>',
  drops: '<path d="M21 4h6l1 10h-8z" fill="currentColor"/><path d="M18 16h12l2 4v20a2 2 0 0 1-2 2H18a2 2 0 0 1-2-2V20z" fill="#fff" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M24 24s-3.5 4-3.5 6.3a3.5 3.5 0 0 0 7 0C27.5 28 24 24 24 24z" fill="currentColor"/>',
  tube: '<path d="M6 19h28l7-3v16l-7-3H6z" fill="#fff" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><rect x="2" y="20" width="5" height="8" rx="1.5" fill="currentColor"/><rect x="12" y="21.5" width="15" height="5" rx="1" fill="currentColor" opacity=".9"/>',
  jar: '<rect x="9" y="12" width="30" height="8" rx="3" fill="currentColor"/><path d="M11 20h26v15a3 3 0 0 1-3 3H14a3 3 0 0 1-3-3z" fill="#fff" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M15 26h18" stroke="currentColor" stroke-width="2.4"/>',
  sachet: '<path d="M13 6h22v36H13z" fill="#fff" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M13 6l2.75 3 2.75-3 2.75 3 2.75-3 2.75 3 2.75-3 2.75 3L35 6M13 42l2.75-3 2.75 3 2.75-3 2.75 3 2.75-3 2.75 3 2.75-3L35 42" fill="none" stroke="currentColor" stroke-width="2"/><rect x="13" y="14" width="22" height="8" fill="currentColor" opacity=".9"/>',
};
const FORM_NAME = { tablet: "ยาเม็ด", capsule: "แคปซูล", liquid: "ยาน้ำ", drops: "ยาหยอดตา", tube: "ครีม เจล", jar: "ยาหม่อง", sachet: "ผงในซอง" };
const formIcon = (f) => `<svg viewBox="0 0 48 48" aria-hidden="true">${FORM_ICON[f] || FORM_ICON.tablet}</svg>`;
/* ฉลากสำหรับโมเดล 3D */
const label3d = (d, data) => ({ form: d.form, name: d.name_th.replace(/\s*\(.*\)$/, ""), sub: d.what_is, cat: data.cat[d.category]?.name_th,
  color: CAT_COLOR[d.category] || "#0B7A55", rx: d.rx, empty: false, usage: d.usage, white: ["hygiene", "eye-mouth"].includes(d.category) });
const icon = (name, cls = "i") =>
  `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ICONS.pill}</svg>`;
const catIcon = (catId, cls) => icon(CAT_ICON[catId] || "pill", cls);

let _data;
async function loadData() {
  if (!_data) {
    const r = await fetch("/api/drugs");
    if (!r.ok) throw new Error("load failed");
    _data = await r.json();
    _data.cat = Object.fromEntries(_data.categories.map((c) => [c.id, c]));
  }
  return _data;
}

/* ---------- ขนาดตัวอักษร ---------- */
const SIZES = { s: "20px", m: "24px", l: "28px" };
function applySize(key) {
  document.documentElement.style.setProperty("--fs", SIZES[key] || SIZES.s);
  document.querySelectorAll(".textsize button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.size === key)));
  localStorage.setItem("vismeds-size", key);
}
document.documentElement.style.setProperty("--fs", SIZES[localStorage.getItem("vismeds-size")] || SIZES.s);

function chrome(active) {
  const top = document.createElement("header");
  top.className = "top";
  top.innerHTML = `
    <div class="wrap">
      <a class="brand" href="/"><img src="/web/images/logo.png" alt=""><b>VisMedS</b></a>
      <nav aria-label="เมนูหลัก">
        <a href="/" ${active === "home" ? 'aria-current="page"' : ""}>ค้นหายา</a>
        <a href="/my" id="nav-my" ${active === "my" ? 'aria-current="page"' : ""}>ยาของฉัน <span class="badge-n" id="my-count" hidden></span></a>
        <a href="/about" class="hide-sm" ${active === "about" ? 'aria-current="page"' : ""}>วิธีใช้งาน</a>
        <span class="textsize" role="group" aria-label="ขนาดตัวอักษร" id="textsize">
          <span>ขนาดตัวอักษร</span>
          <button type="button" class="s" data-size="s" aria-label="ตัวอักษรปกติ">ก</button>
          <button type="button" class="m" data-size="m" aria-label="ตัวอักษรใหญ่">ก</button>
          <button type="button" class="l" data-size="l" aria-label="ตัวอักษรใหญ่มาก">ก</button>
        </span>
        ${active === "home" ? `<button type="button" class="tour-open" id="tour-open" aria-label="พาชมวิธีใช้">${icon("help")}<span class="t">พาชม</span></button>` : ""}
      </nav>
    </div>`;
  document.body.prepend(top);
  top.querySelectorAll(".textsize button").forEach((b) => b.addEventListener("click", () => applySize(b.dataset.size)));
  applySize(localStorage.getItem("vismeds-size") || "s");
  myCount();

  const foot = document.createElement("footer");
  foot.className = "foot";
  foot.innerHTML = `
    <div class="wrap">
      <a class="sos" href="tel:1669">${icon("phone")} ฉุกเฉิน โทร 1669</a>
      <p>ข้อมูลในเว็บนี้เป็นความรู้เบื้องต้น ไม่ใช่คำแนะนำของแพทย์ ไม่แน่ใจตรงไหน ถามแพทย์หรือเภสัชกรได้เสมอ</p>
      <p>ส่งรูปยาหรือถามเรื่องยาทาง LINE <a href="${LINE_URL}">@752dppyy</a></p>
    </div>`;
  document.body.append(foot);
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
}

/* ---------- ยาของฉัน (เก็บในเครื่องนี้เท่านั้น ไม่ส่งออกไปไหน) ---------- */
const MY_KEY = "vismeds-my";
const My = {
  all: () => { try { return JSON.parse(localStorage.getItem(MY_KEY)) || []; } catch { return []; } },
  save: (list) => { localStorage.setItem(MY_KEY, JSON.stringify(list)); myCount(); },
  has: (id) => My.all().some((m) => m.id === id),
  add: (id) => { const l = My.all(); if (!l.some((m) => m.id === id)) l.push({ id, times: [], meal: "", note: "" }); My.save(l); },
  remove: (id) => My.save(My.all().filter((m) => m.id !== id)),
  update: (id, patch) => My.save(My.all().map((m) => (m.id === id ? { ...m, ...patch } : m))),
};
function myCount(bump) {
  const el = document.getElementById("my-count"); if (!el) return;
  const n = My.all().length;
  el.hidden = !n; el.textContent = n;
  if (bump) { el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump"); }
}
/* จุดสีเขียวบินจากปุ่มเข้าเมนู "ยาของฉัน" ให้เห็นว่ายาไปอยู่ที่ไหน */
function flyToMy(fromEl) {
  const to = document.getElementById("nav-my");
  if (!to || reduceMotion) { myCount(true); return; }
  const a = fromEl.getBoundingClientRect(), b = to.getBoundingClientRect();
  const dot = document.createElement("span"); dot.className = "fly"; document.body.append(dot);
  const x0 = a.left + a.width / 2, y0 = a.top + a.height / 2, x1 = b.left + b.width / 2, y1 = b.top + b.height / 2;
  dot.animate([{ transform: `translate(${x0}px, ${y0}px) scale(1)` },
               { transform: `translate(${(x0 + x1) / 2}px, ${Math.min(y0, y1) - 120}px) scale(1.3)`, offset: .5 },
               { transform: `translate(${x1}px, ${y1}px) scale(.4)` }],
              { duration: 700, easing: "cubic-bezier(.5,0,.6,1)" }).finished.then(() => { dot.remove(); myCount(true); });
}
let toastTimer;
function toast(html) {
  let t = document.querySelector(".toast");
  if (!t) { t = document.createElement("div"); t.className = "toast"; t.setAttribute("role", "status"); document.body.append(t); }
  t.innerHTML = `<span>${html.replace(/ <a /, "</span> <a ")}`;
  requestAnimationFrame(() => t.classList.add("on"));
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("on"), 4200);
}

/* ---------- เสียงอ่าน ----------
   หลัก: ไฟล์เสียงที่สร้างไว้ล่วงหน้า (เสียงไทยแบบ neural ชัดและอ่านถูก)
   สำรอง: เสียงของเครื่อง — ทำข้อความให้อ่านง่ายก่อน แล้วอ่านทีละประโยค เลือกเสียงไทยที่ดีที่สุด */
const SAY = [[/\(([^)]*[A-Za-z][^)]*)\)/g, ""], [/[()]/g, " "], [/มก\./g, "มิลลิกรัม"], [/มล\./g, "มิลลิลิตร"],
             [/NSAIDs?/g, "เอ็นเสด"], [/\bORS\b/g, "โอ อาร์ เอส"], [/\bLDL\b/g, "แอล ดี แอล"], [/%/g, " เปอร์เซ็นต์"],
             [/\b1669\b/g, "หนึ่ง หก หก เก้า"], [/(\d),(\d{3})/g, "$1$2"], [/(\d+)\s*-\s*(\d+)/g, "$1 ถึง $2"], [/\//g, " หรือ "]];
const speakable = (t) => SAY.reduce((s, [a, b]) => s.replace(a, b), String(t)).replace(/\s+/g, " ").trim();
const canSpeak = "speechSynthesis" in window;
function thaiVoice() {
  const vs = speechSynthesis.getVoices().filter((v) => v.lang && v.lang.toLowerCase().startsWith("th"));
  return vs.find((v) => /natural|online|premwadee|niwat|google/i.test(v.name)) || vs[0] || null;
}
function speakLines(lines, onEnd) {
  speechSynthesis.cancel();
  const queue = lines.map(speakable).filter(Boolean);
  const v = thaiVoice();
  queue.forEach((text, i) => {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "th-TH"; u.rate = 0.9; if (v) u.voice = v;
    if (i === queue.length - 1) { u.onend = onEnd; u.onerror = onEnd; }
    speechSynthesis.speak(u);
  });
}

/* รูปยาในการ์ด: รูปจริงถ้ามี ไม่งั้นใช้ภาพเงาตามรูปแบบยา */
function picture(d) {
  return d.image
    ? `<img src="/web/images/${esc(d.image)}" alt="" loading="lazy" decoding="async">`
    : formIcon(d.form);
}
function tileHTML(d) {
  return `<li class="tile"><a href="/drug/${encodeURIComponent(d.id)}" style="--band:${CAT_COLOR[d.category] || "#0B7A55"}">
    <div class="pic">${picture(d)}</div>
    <div class="txt"><h3>${esc(d.name_th)}</h3><p>${esc(d.what_is)}</p>
      <div class="tags">${d.rx ? '<span class="tag rx">ยาตามแพทย์สั่ง</span>' : '<span class="tag otc">ซื้อได้ที่ร้านยา</span>'}
      <span class="tag form">${FORM_NAME[d.form] || "ยา"}</span></div></div></a></li>`;
}

/* ---------- พาชมวิธีใช้: เจาะช่องแสงรอบจุดที่ต้องดู + กล่องคำอธิบาย ----------
   steps: [{ el, title, text }] — กดต่อไป/ย้อน/ข้าม ได้ทุกเมื่อ ปุ่ม Esc ปิด */
function runTour(steps, onDone) {
  let i = 0;
  const root = document.createElement("div");
  root.className = "tour";
  root.innerHTML = `<div class="hole"></div>
    <div class="bubble" role="dialog" aria-modal="true" aria-labelledby="tour-h">
      <span class="step"></span><h3 id="tour-h"></h3><p></p>
      <div class="row"><button type="button" class="skip">ข้าม ไม่ต้องพาชม</button>
        <span><button type="button" class="btn prev">ย้อน</button> <button type="button" class="btn primary next">ต่อไป</button></span></div>
    </div>`;
  document.body.append(root);
  const hole = root.querySelector(".hole"), bub = root.querySelector(".bubble");
  const prev = root.querySelector(".prev"), next = root.querySelector(".next");
  function place() {
    const el = document.querySelector(steps[i].el);
    const r = el.getBoundingClientRect(), pad = 10;
    Object.assign(hole.style, { left: `${r.left - pad}px`, top: `${r.top - pad}px`, width: `${r.width + pad * 2}px`, height: `${r.height + pad * 2}px` });
    const bw = bub.offsetWidth, bh = bub.offsetHeight, vw = innerWidth, vh = innerHeight;
    let top = r.bottom + pad + 16;
    if (top + bh > vh - 12) top = Math.max(12, r.top - pad - 16 - bh);
    const left = Math.min(Math.max(12, r.left + r.width / 2 - bw / 2), vw - bw - 12);
    Object.assign(bub.style, { top: `${top}px`, left: `${left}px` });
  }
  function show() {
    const s = steps[i];
    root.querySelector(".step").textContent = `จุดที่ ${i + 1} จาก ${steps.length}`;
    root.querySelector("h3").textContent = s.title;
    root.querySelector("p").textContent = s.text;
    prev.hidden = i === 0;
    next.textContent = i === steps.length - 1 ? "เข้าใจแล้ว เริ่มใช้งาน" : "ต่อไป";
    document.querySelector(s.el).scrollIntoView({ block: "center", behavior: reduceMotion ? "auto" : "smooth" });
    place();
    setTimeout(place, reduceMotion ? 0 : 420);
    next.focus({ preventScroll: true });
  }
  function close() {
    root.remove(); removeEventListener("resize", place); removeEventListener("scroll", place);
    document.removeEventListener("keydown", key); onDone?.();
  }
  function key(e) { if (e.key === "Escape") close(); }
  next.addEventListener("click", () => (i < steps.length - 1 ? (i++, show()) : close()));
  prev.addEventListener("click", () => { if (i > 0) { i--; show(); } });
  root.querySelector(".skip").addEventListener("click", close);
  addEventListener("resize", place); addEventListener("scroll", place, { passive: true });
  document.addEventListener("keydown", key);
  show();
}
