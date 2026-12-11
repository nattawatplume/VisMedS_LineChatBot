/* ส่วนที่ทุกหน้าใช้ร่วมกัน: โหลดข้อมูลยา, ไอคอน, แถบบน/ท้าย, ขนาดตัวอักษร, อ่านออกเสียง */
const LINE_URL = "https://line.me/R/ti/p/@752dppyy";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------- ไอคอนเส้น (แทนอีโมจิ) ---------- */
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
};
const CAT_ICON = { pain: "pill", cold: "wind", stomach: "stomach", "eye-mouth": "eye", skin: "tube",
                   vitamin: "leaf", chronic: "heart", mind: "moon", hygiene: "drop" };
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
  document.querySelectorAll(".textsize button").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.size === key)));
  localStorage.setItem("vismeds-size", key);
  window.dispatchEvent(new Event("vismeds:resize"));
}
// ตั้งขนาดก่อนวาดหน้า กันตัวหนังสือกระโดด
document.documentElement.style.setProperty("--fs", SIZES[localStorage.getItem("vismeds-size")] || SIZES.s);

function chrome(active) {
  const top = document.createElement("header");
  top.className = "top";
  top.innerHTML = `
    <div class="wrap">
      <a class="brand" href="/"><img src="/web/images/logo.png" alt=""><b>VisMedS</b></a>
      <nav aria-label="เมนูหลัก">
        <a href="/" ${active === "home" ? 'aria-current="page"' : ""}>ค้นหายา</a>
        <a href="/about" class="hide-sm" ${active === "about" ? 'aria-current="page"' : ""}>วิธีใช้งาน</a>
        <span class="textsize" role="group" aria-label="ขนาดตัวอักษร">
          <button type="button" class="s" data-size="s" aria-label="ตัวอักษรปกติ">ก</button>
          <button type="button" class="m" data-size="m" aria-label="ตัวอักษรใหญ่">ก</button>
          <button type="button" class="l" data-size="l" aria-label="ตัวอักษรใหญ่มาก">ก</button>
        </span>
      </nav>
    </div>`;
  document.body.prepend(top);
  top.querySelectorAll(".textsize button").forEach((b) =>
    b.addEventListener("click", () => applySize(b.dataset.size)));
  applySize(localStorage.getItem("vismeds-size") || "s");

  const foot = document.createElement("footer");
  foot.className = "foot";
  foot.innerHTML = `
    <div class="wrap">
      <a class="sos" href="tel:1669">${icon("phone")} ฉุกเฉิน โทร 1669</a>
      <p>ข้อมูลในเว็บนี้เป็นความรู้เบื้องต้น ไม่ใช่คำแนะนำของแพทย์ ไม่แน่ใจตรงไหน ถามแพทย์หรือเภสัชกรได้เสมอ</p>
      <p>ส่งรูปยาหรือถามเรื่องยาทาง LINE <a href="${LINE_URL}">@752dppyy</a></p>
    </div>`;
  document.body.append(foot);
}

/* ---------- อ่านออกเสียง (เสียงของเครื่อง) ---------- */
const canSpeak = "speechSynthesis" in window;
function speak(text, onEnd) {
  if (!canSpeak) return false;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "th-TH";
  u.rate = 0.85;
  const v = speechSynthesis.getVoices().find((x) => x.lang && x.lang.toLowerCase().startsWith("th"));
  if (v) u.voice = v;
  u.onend = onEnd; u.onerror = onEnd;
  speechSynthesis.speak(u);
  return true;
}

/* รูปยา: ตั้ง view-transition-name เดียวกันทั้งในรายการและหน้ายา รูปจึงขยายต่อเนื่องตอนเปลี่ยนหน้า */
function picture(d, withName = true) {
  const vt = withName ? ` style="view-transition-name: pic-${esc(d.id)}"` : "";
  return d.image
    ? `<img src="/web/images/${esc(d.image)}" alt="ภาพตัวอย่าง ${esc(d.name_th)}" loading="lazy"${vt}>`
    : `<svg class="i noimg" viewBox="0 0 24 24" aria-hidden="true"${vt}>${ICONS[CAT_ICON[d.category]] || ICONS.pill}</svg>`;
}
