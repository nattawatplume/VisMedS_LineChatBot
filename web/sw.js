/* เปิดเว็บได้แม้สัญญาณเน็ตหาย: เก็บหน้าเว็บ ข้อมูลยา ฟอนต์ และโมเดล 3D ไว้ในเครื่องหลังเปิดครั้งแรก
   หน้าเว็บ/ข้อมูลยา = ลองเน็ตก่อน (ได้ข้อมูลล่าสุด) ถ้าไม่มีเน็ตใช้ของที่เก็บไว้
   ไฟล์ประกอบ (css js ฟอนต์ three.js เสียง) = ใช้ของในเครื่องก่อน เร็วกว่า */
const V = "vismeds-v3";
const CORE = ["/", "/my", "/about", "/web/drug.html", "/web/style.css", "/web/app.js", "/web/med3d.js",
              "/web/images/logo.png", "/api/drugs", "/manifest.webmanifest"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(V).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function networkFirst(req, fallbackUrl) {
  const c = await caches.open(V);
  try {
    const res = await fetch(req);
    if (res.ok) c.put(req, res.clone());
    return res;
  } catch {
    return (await c.match(req, { ignoreSearch: true })) || (fallbackUrl && c.match(fallbackUrl)) || Response.error();
  }
}
async function cacheFirst(req) {
  const c = await caches.open(V);
  const hit = await c.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok || res.type === "opaque") c.put(req, res.clone());
  return res;
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (req.headers.has("range")) return;                     // เสียงที่เล่นแบบเลื่อนตำแหน่ง ให้เบราว์เซอร์จัดการเอง
  if (req.mode === "navigate") {
    e.respondWith(networkFirst(req, url.pathname.startsWith("/drug/") ? "/web/drug.html" : "/"));
  } else if (url.origin === location.origin && url.pathname === "/api/drugs") {
    e.respondWith(networkFirst(req));
  } else if (url.origin === location.origin && url.pathname.startsWith("/web/")) {
    e.respondWith(networkFirst(req));                       // แก้เว็บแล้วเห็นผลทันที ไม่ค้างของเก่า
  } else if (/^(cdn\.jsdelivr\.net|fonts\.googleapis\.com|fonts\.gstatic\.com)$/.test(url.hostname)) {
    e.respondWith(cacheFirst(req));
  }
});
