/* โมเดลยา 3 มิติตาม "รูปแบบยา" (three.js)
   - 7 รูปแบบ: ยาเม็ดในแผง แคปซูล ยาน้ำในขวด ยาหยอดตา หลอดครีม/เจล ตลับยาหม่อง ผงในซอง
   - ฉลากวาดสดด้วย canvas จากชื่อยาจริง จึงไม่ต้องมีไฟล์โมเดลแยกทีละตัว และไม่ลอกแบบกล่องของยี่ห้อใด
   - ลากเพื่อหมุน (มีแรงเฉื่อย) แตะเฉย ๆ = onTap; เปลี่ยนรูปแบบยาจะมีการแปลงร่างสั้น ๆ
   - วาดเฉพาะตอนมองเห็นบนจอ ถ้าเครื่องไม่รองรับ WebGL หน้าเว็บยังใช้ได้ครบ */
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const INK = "#0F2A22";
const DISPLAY = "Anuphan", BODY = '"IBM Plex Sans Thai Looped"';
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- ฉลาก (canvas) ---------- */
function fit(x, text, weight, family, max, maxW, min = 28) {
  let s = max;
  do { x.font = `${weight} ${s}px ${family}`; s -= 3; } while (x.measureText(text).width > maxW && s > min);
  return s + 3;
}
function clip(x, text, maxW) {
  if (x.measureText(text).width <= maxW) return text;
  let t = text;
  while (t.length > 3 && x.measureText(t + "…").width > maxW) t = t.slice(0, -1);
  return t + "…";
}
function pill(x, text, px, py, color, size = 34) {
  x.font = `700 ${size}px ${BODY}`;
  const w = x.measureText(text).width + size * 1.4, h = size * 1.9;
  x.fillStyle = color; x.beginPath(); x.roundRect(px, py, w, h, h / 2); x.fill();
  x.fillStyle = "#fff"; x.textBaseline = "middle"; x.fillText(text, px + size * .7, py + h / 2 + 1);
  return w;
}
const tagText = (l) => l.empty ? "พิมพ์ชื่อยาเพื่อเปลี่ยนฉลาก" : l.rx ? "ยาตามแพทย์สั่ง" : "ยาทั่วไป";
const tagColor = (l) => l.empty ? "#0B7A55" : l.rx ? "#C42B2B" : "#0B7A55";

function canvasTex(w, h, draw, renderer) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  return t;
}

const DRAW = {
  boxFront: (l) => (x, W, H) => {
    x.fillStyle = "#fff"; x.fillRect(0, 0, W, H);
    x.fillStyle = l.color; x.fillRect(0, 0, 26, H);
    x.fillStyle = l.color; x.globalAlpha = .1; x.fillRect(26, 0, W, H * .22); x.globalAlpha = 1;
    x.fillStyle = l.color; x.font = `700 36px ${BODY}`; x.textBaseline = "middle";
    x.fillText(l.cat || "ฉลากยา", 70, H * .11);
    x.fillStyle = INK; x.textBaseline = "alphabetic";
    const name = l.name || "ยาของคุณ";
    fit(x, name, 700, DISPLAY, 120, W - 130);
    x.fillText(name, 70, H * .5);
    x.font = `500 38px ${BODY}`; x.fillStyle = "#2D4A40";
    x.fillText(clip(x, l.sub || "", W - 130), 70, H * .64);
    pill(x, tagText(l), 70, H * .74, tagColor(l));
    x.fillStyle = INK; let bx = W - 270;
    for (let i = 0; i < 34; i++) { const w = (i * 7919 % 3) + 2; x.fillRect(bx, H * .74, w, 78); bx += w + 4; }
  },
  boxBack: (l) => (x, W, H) => {
    x.fillStyle = "#F3F7F4"; x.fillRect(0, 0, W, H);
    x.fillStyle = l.color; x.fillRect(W - 26, 0, 26, H);
    x.fillStyle = INK; x.font = `700 54px ${DISPLAY}`; x.textBaseline = "top";
    x.fillText("วิธีใช้", 60, 48);
    x.font = `500 34px ${BODY}`;
    let y = 130;
    for (const line of (l.usage || []).slice(0, 5)) { x.fillText(clip(x, "• " + line, W - 140), 60, y); y += 58; }
  },
  boxSide: (l) => (x, W, H) => {
    x.fillStyle = l.color; x.fillRect(0, 0, W, H);
    x.save(); x.translate(W / 2, H / 2); x.rotate(-Math.PI / 2);
    x.fillStyle = "#fff"; x.textAlign = "center"; x.textBaseline = "middle";
    fit(x, l.name || "VisMedS", 700, DISPLAY, 64, H - 50);
    x.fillText(l.name || "VisMedS", 0, 0); x.restore();
  },
  boxTop: (l) => (x, W, H) => {
    x.fillStyle = "#fff"; x.fillRect(0, 0, W, H);
    x.fillStyle = l.color; x.fillRect(0, 0, W, 14); x.fillRect(0, H - 14, W, 14);
    x.fillStyle = INK; x.font = `700 44px ${DISPLAY}`; x.textAlign = "center"; x.textBaseline = "middle";
    x.fillText("VisMedS", W / 2, H / 2);
  },
  /* ฉลากพันรอบขวด: กลางภาพ (u=0.5) คือด้านที่หันเข้าหากล้อง */
  wrap: (l) => (x, W, H) => {
    x.fillStyle = "#fff"; x.fillRect(0, 0, W, H);
    x.fillStyle = l.color; x.fillRect(0, 0, W, H * .14); x.fillRect(0, H * .86, W, H * .14);
    const cx = W / 2, mw = W * .23;
    x.textAlign = "center"; x.fillStyle = INK; x.textBaseline = "alphabetic";
    fit(x, l.name || "ยาของคุณ", 700, DISPLAY, 110, mw);
    x.fillText(l.name || "ยาของคุณ", cx, H * .48);
    x.font = `500 38px ${BODY}`; x.fillStyle = "#2D4A40";
    x.fillText(clip(x, l.sub || "", mw), cx, H * .64);
    x.font = `700 34px ${BODY}`; x.fillStyle = tagColor(l);
    x.fillText(tagText(l), cx, H * .78);
    x.fillStyle = "#fff"; x.font = `700 34px ${DISPLAY}`; x.textBaseline = "middle";
    x.fillText("VisMedS", cx, H * .07);
  },
  /* หลอด: ข้อความวิ่งตามความยาวหลอด */
  tube: (l) => (x, W, H) => {
    x.fillStyle = "#fff"; x.fillRect(0, 0, W, H);
    x.fillStyle = l.color; x.fillRect(0, 0, W, H * .2);
    x.globalAlpha = .12; x.fillRect(0, H * .2, W, H * .8); x.globalAlpha = 1;
    x.save(); x.translate(W / 2, H * .58); x.rotate(-Math.PI / 2);
    x.textAlign = "center"; x.fillStyle = INK; x.textBaseline = "alphabetic";
    fit(x, l.name || "ยาของคุณ", 700, DISPLAY, 96, H * .7);
    x.fillText(l.name || "ยาของคุณ", 0, -6);
    x.font = `500 34px ${BODY}`; x.fillStyle = "#2D4A40"; x.textBaseline = "top";
    x.fillText(clip(x, l.sub || "", H * .7), 0, 18);
    x.restore();
  },
  lid: (l) => (x, W, H) => {
    x.fillStyle = l.color; x.fillRect(0, 0, W, H);
    x.strokeStyle = "rgba(255,255,255,.55)"; x.lineWidth = 10;
    x.beginPath(); x.arc(W / 2, H / 2, W * .4, 0, Math.PI * 2); x.stroke();
    x.fillStyle = "#fff"; x.textAlign = "center"; x.textBaseline = "middle";
    fit(x, l.name || "ยาของคุณ", 700, DISPLAY, 120, W * .66);
    x.fillText(l.name || "ยาของคุณ", W / 2, H / 2 - 10);
    x.font = `600 40px ${BODY}`; x.fillText(clip(x, l.cat || "", W * .55), W / 2, H / 2 + 90);
  },
  sachet: (l) => (x, W, H) => {
    x.fillStyle = "#fff"; x.fillRect(0, 0, W, H);
    x.fillStyle = l.color; x.fillRect(0, 0, W, H * .3);
    x.fillStyle = "#fff"; x.textAlign = "center"; x.textBaseline = "middle";
    x.font = `700 44px ${DISPLAY}`; x.fillText("VisMedS", W / 2, H * .15);
    x.fillStyle = INK; x.textBaseline = "alphabetic";
    fit(x, l.name || "ยาของคุณ", 700, DISPLAY, 104, W - 110);
    x.fillText(l.name || "ยาของคุณ", W / 2, H * .5);
    x.font = `500 36px ${BODY}`; x.fillStyle = "#2D4A40";
    x.fillText(clip(x, l.sub || "", W - 110), W / 2, H * .6);
    x.font = `700 36px ${BODY}`; x.fillStyle = tagColor(l);
    x.fillText("ฉีกซอง ผสมน้ำสะอาด", W / 2, H * .78);
  },
};

/* ---------- รูปทรง ---------- */
const FACE = .42;   // หมุนฉลากชดเชยมุมกล้องเริ่มต้น ให้ชื่อยาหันตรง
const lathe = (pts, seg = 64) => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);
const plastic = (color, o = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: .35, clearcoat: .6, clearcoatRoughness: .25, ...o });

function blister(kind) {
  const g = new THREE.Group();
  const foil = new THREE.Mesh(new RoundedBoxGeometry(1.3, .7, .03, 3, .012),
    new THREE.MeshStandardMaterial({ color: "#DCE3E0", metalness: .9, roughness: .3 }));
  g.add(foil);
  let pillG, pillM;
  if (kind === "capsule") {
    pillG = new THREE.CapsuleGeometry(.1, .25, 8, 18);
    const pos = pillG.attributes.position, col = [];
    const a = new THREE.Color("#0B7A55"), b = new THREE.Color("#F6F3EA");
    for (let i = 0; i < pos.count; i++) { const c = pos.getY(i) > 0 ? a : b; col.push(c.r, c.g, c.b); }
    pillG.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    pillM = new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .2, clearcoat: 1 });
  } else {
    pillG = lathe([[0, -.045], [.1, -.045], [.125, -.02], [.125, .02], [.1, .045], [0, .045]], 40);
    pillG.rotateX(Math.PI / 2);
    pillM = new THREE.MeshStandardMaterial({ color: "#FBFBF8", roughness: .55 });
  }
  const domeM = new THREE.MeshPhysicalMaterial({ color: "#fff", roughness: .05, transmission: .92, thickness: .04, transparent: true, opacity: .5 });
  const domeG = new THREE.SphereGeometry(.15, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2);
  for (let r = 0; r < 2; r++) for (let c = 0; c < 4; c++) {
    const px = -.47 + c * .313, py = .16 - r * .32;
    const p = new THREE.Mesh(pillG, pillM);
    p.position.set(px, py, .07);
    if (kind === "capsule") p.rotation.z = Math.PI / 2 * .2 + (r ? .1 : -.05);
    const d = new THREE.Mesh(domeG, domeM);
    d.position.set(px, py, .015); d.rotation.x = Math.PI / 2; d.scale.set(.95, .6, kind === "capsule" ? 1.6 : 1);
    g.add(p, d);
  }
  g.traverse((o) => { o.castShadow = true; });
  return g;
}

function build(form, l, r) {
  const g = new THREE.Group();
  const tex = (w, h, key) => canvasTex(w, h, DRAW[key](l), r);
  const white = !!l.white;   // ขวดพลาสติกขาว (น้ำยาล้างตา เจลล้างมือ) แทนขวดแก้วสีชา

  if (form === "tablet" || form === "capsule" || !form) {
    const m = [tex(256, 512, "boxSide"), tex(256, 512, "boxSide"), tex(512, 256, "boxTop"), tex(512, 256, "boxTop"),
               tex(1024, 632, "boxFront"), tex(1024, 632, "boxBack")]
      .map((t) => new THREE.MeshStandardMaterial({ map: t, roughness: .45 }));
    const box = new THREE.Mesh(new RoundedBoxGeometry(2.3, 1.42, .72, 5, .06), m);
    box.castShadow = true; box.position.y = .15; g.add(box);
    const b = blister(form === "capsule" ? "capsule" : "tablet");
    b.position.set(-1.25, -.66, .95); b.rotation.set(-1.12, 0, .3);
    g.add(b);
    g.userData.spin = box;
  } else if (form === "liquid") {
    const body = new THREE.Mesh(lathe([[0, -.85], [.5, -.85], [.56, -.79], [.56, .3], [.5, .46], [.3, .6], [.23, .64], [.23, .78], [0, .78]]),
      white ? plastic("#F4F6F4") : new THREE.MeshPhysicalMaterial({ color: "#6B330B", roughness: .12, clearcoat: 1, metalness: 0, sheen: .2 }));
    const label = new THREE.Mesh(new THREE.CylinderGeometry(.565, .565, .92, 72, 1, true, Math.PI, Math.PI * 2),
      new THREE.MeshStandardMaterial({ map: tex(2048, 640, "wrap"), roughness: .5 }));
    label.position.y = -.2; label.rotation.y = FACE;
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(.27, .27, .3, 48), plastic(l.color));
    cap.position.y = .92;
    g.add(body, label, cap);
    g.traverse((o) => { o.castShadow = true; });
    g.scale.setScalar(1.25); g.position.y = .1;
  } else if (form === "drops") {
    const body = new THREE.Mesh(lathe([[0, -.6], [.3, -.6], [.34, -.55], [.34, .2], [.26, .32], [.13, .36], [.13, .42], [0, .42]]), plastic("#F7F8F6"));
    const label = new THREE.Mesh(new THREE.CylinderGeometry(.345, .345, .56, 64, 1, true, Math.PI, Math.PI * 2),
      new THREE.MeshStandardMaterial({ map: tex(1536, 640, "wrap"), roughness: .5 }));
    label.position.y = -.2; label.rotation.y = FACE;
    const nozzle = new THREE.Mesh(lathe([[0, .42], [.11, .42], [.06, .66], [0, .7]], 32), plastic("#FFFFFF", { transmission: .5, transparent: true, opacity: .85 }));
    const cap = new THREE.Mesh(lathe([[0, .4], [.17, .4], [.17, .6], [.09, .92], [0, .94]], 48), plastic(l.color));
    cap.position.y = .02;
    g.add(body, label, nozzle, cap);
    g.traverse((o) => { o.castShadow = true; });
    g.scale.setScalar(1.6); g.position.y = .1;
  } else if (form === "tube") {
    const geo = new THREE.CylinderGeometry(.36, .36, 2.1, 64, 30, true, Math.PI, Math.PI * 2);
    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const t = (pos.getY(i) + 1.05) / 2.1, f = THREE.MathUtils.smoothstep(t, .45, 1);
      pos.setZ(i, pos.getZ(i) * (1 - .93 * f)); pos.setX(i, pos.getX(i) * (1 + .3 * f));
    }
    geo.computeVertexNormals();
    const body = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: tex(512, 1280, "tube"), roughness: .4, side: THREE.DoubleSide }));
    const crimp = new THREE.Mesh(new RoundedBoxGeometry(.98, .16, .05, 2, .02), new THREE.MeshStandardMaterial({ color: l.color, roughness: .5 }));
    crimp.position.y = 1.1;
    const shoulder = new THREE.Mesh(new THREE.CylinderGeometry(.16, .36, .16, 64), new THREE.MeshStandardMaterial({ color: "#fff", roughness: .4 }));
    shoulder.position.y = -1.13;
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(.19, .21, .42, 48), plastic(l.color));
    cap.position.y = -1.42;
    const t = new THREE.Group(); t.add(body, crimp, shoulder, cap);
    t.rotation.z = -Math.PI / 2;
    t.traverse((o) => { o.castShadow = true; });
    g.add(t); g.position.y = -.05;
  } else if (form === "jar") {
    const body = new THREE.Mesh(lathe([[0, -.32], [.72, -.32], [.76, -.26], [.76, .16], [.7, .2], [0, .2]]),
      new THREE.MeshPhysicalMaterial({ color: "#1E3A2F", roughness: .08, clearcoat: 1, transmission: .3, thickness: .4 }));
    const balm = new THREE.Mesh(new THREE.CylinderGeometry(.66, .66, .44, 48), new THREE.MeshStandardMaterial({ color: "#F2D27A", roughness: .3 }));
    balm.position.y = -.07;
    const top = tex(1024, 1024, "lid");
    top.center.set(.5, .5); top.rotation = Math.PI / 2;      // ให้ตัวหนังสือบนฝาตั้งตรงเมื่อมองจากด้านหน้า
    const lid = new THREE.Mesh(new THREE.CylinderGeometry(.8, .8, .22, 72),
      [new THREE.MeshStandardMaterial({ color: l.color, metalness: .55, roughness: .3 }),
       new THREE.MeshStandardMaterial({ map: top, metalness: .3, roughness: .4 }),
       new THREE.MeshStandardMaterial({ color: l.color })]);
    lid.position.y = .3; lid.rotation.y = FACE;
    g.add(body, balm, lid);
    g.traverse((o) => { o.castShadow = true; });
    g.scale.setScalar(1.3); g.rotation.x = .62; g.position.y = -.1;
  } else if (form === "sachet") {
    const face = new THREE.MeshStandardMaterial({ map: tex(768, 1024, "sachet"), roughness: .35, metalness: .15 });
    const edge = new THREE.MeshStandardMaterial({ color: "#E9EEEC", roughness: .35, metalness: .3 });
    const s = new THREE.Mesh(new RoundedBoxGeometry(1.55, 2.06, .16, 4, .07), [edge, edge, edge, edge, face, edge]);
    s.scale.z = .9;
    const seam = new THREE.MeshStandardMaterial({ color: l.color, roughness: .6 });
    for (const y of [1.08, -1.08]) {
      const c = new THREE.Mesh(new THREE.BoxGeometry(1.55, .14, .04), seam); c.position.y = y; s.add(c);
    }
    s.traverse((o) => { o.castShadow = true; });
    g.add(s); g.rotation.z = -.12; g.position.y = .1;
  }
  return g;
}

function dispose(obj) {
  obj.traverse((o) => {
    if (o.isMesh) {
      [].concat(o.material).forEach((m) => { m.map?.dispose(); m.dispose(); });
      o.geometry.dispose();
    }
  });
}

/* ---------- ฉาก ---------- */
export function createStage(host, opts = {}) {
  const canvas = document.createElement("canvas");
  canvas.setAttribute("aria-hidden", "true");
  host.prepend(canvas);
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" }); }
  catch { host.classList.add("no3d"); canvas.remove(); return null; }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;   // สีฉลากตรงตามจริง ไม่ซีด
  renderer.toneMappingExposure = 0.95;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture;
  scene.environmentIntensity = .75;
  pm.dispose();
  const camera = new THREE.PerspectiveCamera(30, 1, .1, 50);
  camera.lookAt(0, 0, 0);
  scene.add(new THREE.HemisphereLight("#ffffff", "#CFE3D8", .6));
  const key = new THREE.DirectionalLight("#ffffff", 1.6);
  key.position.set(2.5, 5, 3.5); key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 8;
  Object.assign(key.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3 });
  scene.add(key);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.ShadowMaterial({ opacity: .16 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -1.15; floor.receiveShadow = true;
  scene.add(floor);

  const pivot = new THREE.Group(); scene.add(pivot);
  let label = { form: "tablet", color: "#0B7A55", name: "", sub: "", cat: "", rx: false, empty: true, usage: [], ...opts.label };
  let model = build(label.form, label, renderer); pivot.add(model);

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.position.set(0, .7, w / h < 1 ? 8 : 6.6);
    camera.lookAt(0, -.05, 0);
    camera.updateProjectionMatrix();
    kick();
  }
  new ResizeObserver(resize).observe(host);

  /* หมุนด้วยการลาก */
  const BASE = -.42;
  let yaw = BASE, pitch = .1, vYaw = 0, dragging = false, moved = 0, last = null;
  canvas.addEventListener("pointerdown", (e) => { dragging = true; moved = 0; last = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); opts.onInteract?.(); kick(); });
  canvas.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const dx = e.clientX - last[0], dy = e.clientY - last[1];
    moved += Math.abs(dx) + Math.abs(dy);
    vYaw = dx * .012; yaw += vYaw;
    pitch = Math.max(-.5, Math.min(.65, pitch + dy * .007));
    last = [e.clientX, e.clientY];
  });
  canvas.addEventListener("pointerup", () => { dragging = false; if (moved < 6) opts.onTap?.(); });
  canvas.addEventListener("pointercancel", () => { dragging = false; });

  /* เปลี่ยนยา: รูปแบบเดิม = หมุนรอบแล้วเปลี่ยนฉลาก, คนละรูปแบบ = ยุบแล้วเกิดใหม่ */
  let anim = null;
  function show(next) {
    next = { ...label, ...next };
    if (next.name === label.name && next.form === label.form && next.sub === label.sub) return;
    const swap = () => { pivot.remove(model); dispose(model); label = next; model = build(label.form, label, renderer); pivot.add(model); };
    if (reduce) { swap(); kick(); return; }
    anim = { t0: performance.now(), kind: next.form === label.form ? "spin" : "morph", from: yaw, swap, done: false };
    kick();
  }

  let visible = true, running = false;
  new IntersectionObserver((e) => { visible = e[0].isIntersecting; if (visible) kick(); }).observe(host);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) kick(); });
  const clock = new THREE.Clock();
  function kick() { if (!running && visible && !document.hidden) { running = true; requestAnimationFrame(frame); } }
  function frame(now) {
    if (!visible || document.hidden) { running = false; return; }
    const t = clock.getElapsedTime();
    let s = 1;
    if (anim) {
      const k = Math.min((now - anim.t0) / (anim.kind === "spin" ? 850 : 760), 1);
      if (anim.kind === "spin") {
        yaw = anim.from + (1 - Math.pow(1 - k, 3)) * Math.PI * 2;
        if (k > .45 && !anim.done) { anim.swap(); anim.done = true; }
        if (k >= 1) { yaw = anim.from; anim = null; }
      } else {
        if (k < .4) s = 1 - THREE.MathUtils.smoothstep(k, 0, .4);
        else {
          if (!anim.done) { anim.swap(); anim.done = true; yaw = BASE - 1.2; }
          const q = (k - .4) / .6; s = 1 + Math.sin(q * Math.PI) * .08 * (1 - q) - Math.pow(1 - q, 3);
        }
        yaw += (BASE - yaw) * .12;
        if (k >= 1) { anim = null; s = 1; }
      }
    } else if (!dragging) {
      vYaw *= .94; yaw += vYaw;
      if (Math.abs(vYaw) < .002) yaw += (BASE + (reduce ? 0 : Math.sin(t * .45) * .2) - yaw) * .03;
      pitch += (.1 - pitch) * .03;
    }
    pivot.scale.setScalar(Math.max(s, .001));
    pivot.rotation.set(pitch, yaw, 0);
    pivot.position.y = reduce ? 0 : Math.sin(t * 1.1) * .05;
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }
  resize();

  /* ภาพนิ่งสำหรับการ์ด LINE / รูปแชร์: หันหน้าตรงมุมสวย ไม่ลอย แล้วคืนเป็น canvas */
  function snapshot() {
    if (anim) { if (!anim.done) anim.swap(); anim = null; }   // แท็บเบื้องหลังไม่วาดเฟรม: เปลี่ยนโมเดลให้เสร็จก่อนถ่าย
    yaw = BASE; pivot.scale.setScalar(1); pivot.rotation.set(.1, BASE, 0); pivot.position.y = 0;
    renderer.render(scene, camera);
    const c = document.createElement("canvas"); c.width = canvas.width; c.height = canvas.height;
    c.getContext("2d").drawImage(canvas, 0, 0);
    return c;
  }
  return { show, snapshot, stop: () => { visible = false; } };
}
