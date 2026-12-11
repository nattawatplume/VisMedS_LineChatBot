/* ส่วนที่ทุกหน้าใช้ร่วมกัน: โหลดข้อมูลยา, แถบบน/ท้าย, ปรับขนาดตัวอักษร, อ่านออกเสียง */
const LINE_URL = "https://line.me/R/ti/p/@752dppyy";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let _data;
async function loadData() {
  if (!_data) {
    const r = await fetch("/api/drugs");
    if (!r.ok) throw new Error("โหลดข้อมูลยาไม่สำเร็จ");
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
}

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
      <a class="sos" href="tel:1669">🚑 ฉุกเฉิน โทร 1669</a>
      <p>ข้อมูลนี้เป็นความรู้เบื้องต้นเท่านั้น ไม่ใช่คำแนะนำทางการแพทย์ ถ้าไม่แน่ใจ ถามแพทย์หรือเภสัชกรทุกครั้ง</p>
      <p>ถามเรื่องยาหรือส่งรูปยาได้ทาง LINE <a href="${LINE_URL}">@752dppyy</a> · ทีม VisMedS</p>
    </div>`;
  document.body.append(foot);
}

/* ---------- อ่านออกเสียง (เสียงของเครื่อง) ---------- */
const canSpeak = "speechSynthesis" in window;
function thaiVoice() {
  return speechSynthesis.getVoices().find((v) => v.lang && v.lang.toLowerCase().startsWith("th"));
}
function speak(text, onEnd) {
  if (!canSpeak) return false;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "th-TH";
  u.rate = 0.85;                       // ช้าลงเล็กน้อยให้ฟังทัน
  const v = thaiVoice();
  if (v) u.voice = v;
  u.onend = onEnd; u.onerror = onEnd;
  speechSynthesis.speak(u);
  return true;
}

function picture(d, cat) {
  return d.image
    ? `<img src="/web/images/${esc(d.image)}" alt="ภาพตัวอย่าง ${esc(d.name_th)}" loading="lazy">`
    : `<span class="noimg" aria-hidden="true">${cat ? cat.emoji : "💊"}</span>`;
}
