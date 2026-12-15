"""การ์ด Flex Message ของบอท — ดีไซน์ "แคปซูลกับวงโค้ง" (แคนวาส VisMedS LINE rich menu and cards)
สีเขียวจากโลโก้ หัวการ์ดไล่สี ปุ่มทรงแคปซูล ตัวใหญ่ คอนทราสต์สูง
การ์ดยาแบ่งเป็น 3 ใบให้ปัดดู: ภาพรวม > วิธีใช้ > ข้อควรระวัง
ทุกฟังก์ชันคืน dict ตามสเปก Flex ของ LINE (ทดสอบได้โดยไม่ต้องต่อ LINE)
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

from app.drugs.repository import Drug, DrugRepository

GREEN, GREEN_L, GREEN_D = "#0E9F4F", "#14A355", "#0B6B39"
INK, INK2 = "#0B3B22", "#2F5A42"
MINT, MINT2, MINT_LINE = "#EEF8F1", "#DDF6E5", "#BFE3CB"
AMBER, AMBER_D, AMBER_INK, AMBER_INK2 = "#FFC233", "#F5A400", "#3A2600", "#5A3D00"
CREAM, AMBER_LINE = "#FFFBEF", "#F2D58A"
RED, RED_L, RED_D, RED_BG, RED_INK, RED_INK2 = "#C62828", "#E53935", "#B71C1C", "#FDE7E5", "#8E1414", "#6B0F0F"
WHITE = "#FFFFFF"
CAT_COLOR = {"pain": "#2F5BD3", "cold": "#0E7C86", "stomach": "#3C7D22", "eye-mouth": "#0277BD", "skin": "#C4511A",
             "vitamin": "#9A6B00", "chronic": "#C42B2B", "mind": "#6A3FC4", "hygiene": "#00838F"}

CAMERA_URI = "https://line.me/R/nv/camera/"
CAMERA_ROLL_URI = "https://line.me/R/nv/cameraRoll/single"
RENDERS = Path(__file__).resolve().parents[2] / "web" / "renders"


def pb(**data: str) -> str:
    return urlencode(data)


# ---------- ชิ้นส่วน ----------
def _text(text: str, size: str = "lg", **kw) -> dict:
    return {"type": "text", "text": text, "size": size, "wrap": kw.pop("wrap", True), "color": kw.pop("color", INK), **kw}


def _box(contents: list, layout: str = "vertical", **kw) -> dict:
    return {"type": "box", "layout": layout, "contents": contents, **kw}


def _grad(start: str, end: str, angle: str = "135deg") -> dict:
    return {"type": "linearGradient", "angle": angle, "startColor": start, "endColor": end}


def _darken(hex_color: str, k: float = 0.62) -> str:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(int(r * k), int(g * k), int(b * k))


def _postback(data: str, display: str | None = None) -> dict:
    a = {"type": "postback", "data": data}
    if display:
        a["displayText"] = display
    return a


def _uri(uri: str) -> dict:
    return {"type": "uri", "uri": uri}


def _capsule(label: str, action: dict, kind: str = "primary") -> dict:
    """ปุ่มทรงแคปซูล: primary เขียวไล่สี / danger แดงไล่สี / outline ขอบเขียว / outline-amber"""
    style = {
        "primary": dict(background=_grad(GREEN, GREEN_D, "90deg")),
        "danger": dict(background=_grad(RED_L, RED_D, "90deg")),
        "outline": dict(borderWidth="2px", borderColor=MINT_LINE),
        "outline-amber": dict(borderWidth="2px", borderColor=AMBER_LINE),
    }[kind]
    ink = {"outline": GREEN_D, "outline-amber": AMBER_INK2}.get(kind, WHITE)
    return _box([_text(label, "md", color=ink, weight="bold", align="center", wrap=False)],
                height="52px", cornerRadius="26px", justifyContent="center", paddingStart="lg", paddingEnd="lg",
                action={**action, "label": label[:40]}, **style)


def _chip_pair(left: str, right: str, lbg: str = GREEN, lfg: str = WHITE, rbg: str = WHITE, rfg: str = GREEN_D) -> dict:
    """ป้ายสองสีแบบแคปซูล"""
    def half(t: str, bg: str, fg: str) -> dict:
        return _box([_text(t, "sm", color=fg, weight="bold", wrap=False)], backgroundColor=bg,
                    paddingStart="md", paddingEnd="md", justifyContent="center", flex=0)
    return _box([half(left, lbg, lfg), half(right, rbg, rfg)], "horizontal", height="32px", cornerRadius="16px", flex=0)


def _ring(size: int, width: int, color: str, **pos) -> dict:
    """วงแหวนตกแต่งมุมหัวการ์ด (มาจากวงโค้งในโลโก้)"""
    return _box([], position="absolute", width=f"{size}px", height=f"{size}px", cornerRadius=f"{size // 2}px",
                borderWidth=f"{width}px", borderColor=color, **pos)


def _head(title: str, sub: str, start: str, end: str, ink: str, sub_ink: str, ring: str) -> dict:
    return _box([_ring(220, 22, ring, offsetEnd="-70px", offsetTop="-70px"),
                 _text(sub, "sm", color=sub_ink, weight="bold"),
                 _text(title, "xxl", color=ink, weight="bold")],
                background=_grad(start, end), paddingAll="xl", paddingBottom="xxl")


def _dot(color: str) -> dict:
    return _box([], width="10px", height="10px", cornerRadius="5px", backgroundColor=color, flex=0, offsetTop="10px")


def _bullets(items, color: str = INK, dot: str = GREEN) -> list:
    return [_box([_dot(dot), _text(i, "md", color=color, flex=1)], "horizontal", spacing="md", margin="md") for i in items]


def _num(n: int, bg: str = AMBER, fg: str = AMBER_INK, size: int = 34) -> dict:
    return _box([_text(str(n), "md", color=fg, weight="bold", align="center")], width=f"{size}px", height=f"{size}px",
                cornerRadius=f"{size // 2}px", backgroundColor=bg, justifyContent="center", flex=0)


def _numbered(items, size: str = "lg") -> list:
    return [_box([_num(n), _text(i, size, flex=1, weight="bold")], "horizontal", spacing="md", margin="lg")
            for n, i in enumerate(items, 1)]


def _panel(title: str, body: list, bg: str = MINT, ink: str = INK, margin: str = "lg") -> dict:
    return _box([_text(title, "md", weight="bold", color=ink), *body], backgroundColor=bg, cornerRadius="16px",
                paddingAll="lg", margin=margin)


def _pager(i: int, hint: str) -> dict:
    dots = [_box([], width="22px" if n == i else "8px", height="8px", cornerRadius="4px",
                 backgroundColor=GREEN if n == i else MINT_LINE, flex=0) for n in range(3)]
    return _box([*dots, _text(hint, "xs", color=INK2, weight="bold", flex=0, margin="md", wrap=False)],
                "horizontal", spacing="sm", justifyContent="center", alignItems="center", margin="md")


def _short(drug: Drug) -> str:
    return drug.name_th.split(" (")[0]


def render_url(drug: Drug, base_url: str) -> str | None:
    """ภาพ 3 มิติของยา (สร้างจาก scripts/render_drug_images.py)"""
    if (RENDERS / f"{drug.id}.jpg").exists():
        return f"{base_url.rstrip('/')}/web/renders/{drug.id}.jpg"
    return None


def _image(url: str, mode: str = "cover", bg: str = MINT) -> dict:
    return {"type": "image", "url": url, "size": "full", "aspectRatio": "4:3", "aspectMode": mode, "backgroundColor": bg}


# ---------- การ์ดยา (3 ใบ) ----------
def drug_overview(repo: DrugRepository, drug: Drug, base_url: str) -> dict:
    cat = repo.category(drug.category)
    chip = _chip_pair(cat.name_th if cat else "ยา", "ยาตามแพทย์สั่ง" if drug.rx else "ซื้อได้ที่ร้านยา",
                      rfg=RED if drug.rx else GREEN_D)
    body = [_text(drug.name_th, "xxl", weight="bold"),
            _text(drug.generic, "sm", color=INK2, weight="bold"),
            _text(drug.about or drug.what_is, "md", margin="lg")]
    if drug.rx:
        body.append(_panel("กินตามที่แพทย์สั่งเท่านั้น", [_text("ห้ามเพิ่ม ลด หรือหยุดยาเอง", "md", color=RED_INK2)],
                           RED_BG, RED_INK))
    elif drug.usage:
        body.append(_panel("ใช้อย่างไร", [_text(drug.usage[0], "md", weight="bold", margin="sm")]))
    footer = []
    if repo.audio_file(drug):
        footer.append(_capsule("ฟังวิธีใช้ยา", _postback(pb(a="audio", d=drug.id), "ขอฟังวิธีใช้")))
    footer.append(_capsule("อ่านตัวใหญ่ ดูภาพ 3 มิติ", _uri(repo.page_url(drug, base_url)),
                           "outline" if footer else "primary"))
    footer.append(_pager(0, "ปัดซ้าย ดูวิธีใช้"))
    bubble = {"type": "bubble", "size": "giga",
              "body": _box(body, paddingAll="xl", paddingBottom="md"),
              "footer": _box(footer, spacing="sm", paddingAll="lg", paddingTop="md")}
    url = render_url(drug, base_url) or (repo.image_url(drug, base_url) if drug.image else None)
    if url:
        bubble["hero"] = _box([_image(url), _box([chip], position="absolute", offsetTop="14px", offsetStart="14px")],
                              paddingAll="0px")
    else:
        body.insert(0, _box([chip], paddingBottom="md"))
    return bubble


def drug_howto(drug: Drug) -> dict:
    body = []
    if drug.rx:
        body.append(_text("ขนาดยาให้ดูตามฉลากที่แพทย์หรือเภสัชกรเขียนให้คุณ", "md", weight="bold", color=GREEN_D))
    body += _numbered(drug.usage)
    if drug.missed_dose:
        body.append(_panel("ถ้าลืมกินยา", [_text(drug.missed_dose, "md", margin="sm")], margin="xl"))
    if drug.storage:
        body.append(_panel("เก็บยาอย่างไร", [_text(drug.storage, "md", margin="sm")], margin="md"))
    if drug.indications:
        body.append(_text("ใช้รักษา", "md", weight="bold", margin="xl"))
        body += _bullets(drug.indications)
    return {"type": "bubble", "size": "giga",
            "header": _head("วิธีใช้", f"{_short(drug)}  2/3", GREEN_L, GREEN_D, WHITE, "#D6F5E0", "#FFFFFF2E"),
            "body": _box(body, paddingAll="xl")}


def drug_caution(drug: Drug) -> dict:
    body = [*_bullets(drug.warnings, dot=AMBER_D)]
    if drug.avoid_if:
        body += [_text("ใครไม่ควรใช้ หรือต้องถามก่อน", "md", weight="bold", margin="xl"), *_bullets(drug.avoid_if, dot=AMBER_D)]
    if drug.side_effects:
        body += [_text("อาการข้างเคียงที่อาจเจอ", "md", weight="bold", margin="xl"), *_bullets(drug.side_effects, dot=AMBER_D)]
    if drug.see_doctor:
        body.append(_panel("ไปโรงพยาบาลทันที ถ้ามีอาการ", _bullets(drug.see_doctor, RED_INK2, RED), RED_BG, RED_INK, "xl"))
    return {"type": "bubble", "size": "giga",
            "header": _head("ข้อควรระวัง", f"{_short(drug)}  3/3", "#FFD25C", AMBER_D, AMBER_INK, AMBER_INK2, "#FFFFFF4D"),
            "body": _box(body, paddingAll="xl", backgroundColor=CREAM),
            "footer": _box([_capsule("โทร 1669 ฉุกเฉิน", _uri("tel:1669"), "danger"),
                            _capsule("ถามเรื่องยานี้", _postback(pb(a="ask", d=drug.id), "ขอถามเรื่องยานี้"), "outline-amber")],
                           spacing="sm", paddingAll="lg", backgroundColor=CREAM)}


def drug_card(repo: DrugRepository, drug: Drug, base_url: str) -> dict:
    """การ์ดข้อมูลยาเต็ม: carousel 3 ใบ"""
    return {"type": "carousel", "contents": [drug_overview(repo, drug, base_url), drug_howto(drug), drug_caution(drug)]}


# ---------- ถามยืนยัน ----------
def confirm_bubble(repo: DrugRepository, drug: Drug, base_url: str, question: str) -> dict:
    """มีรูปยาให้เทียบกับของจริงในมือ (รูปถ่ายจริงก่อน ไม่มีจึงใช้ภาพ 3 มิติ)"""
    bubble = {
        "type": "bubble", "size": "mega",
        "body": _box([
            _chip_pair("ตรวจสอบ", question, GREEN_D, WHITE, MINT2, GREEN_D),
            _text(drug.name_th, "xl", weight="bold", margin="lg"),
            _text(drug.generic, "sm", color=INK2, weight="bold"),
            _text("เทียบชื่อกับฉลากบนกล่องหรือซองในมือก่อนกดนะคะ", "md", margin="lg"),
        ], paddingAll="xl"),
        "footer": _box([
            _capsule("ใช่ ยานี้", _postback(pb(a="yes", d=drug.id), f"ใช่ {drug.name_th}")),
            _capsule("ไม่ใช่", _postback(pb(a="no"), "ไม่ใช่ยานี้"), "outline"),
        ], spacing="sm", paddingAll="lg"),
    }
    url = repo.image_url(drug, base_url) if drug.image else render_url(drug, base_url)
    if url:
        bubble["hero"] = _image(url, "fit", WHITE)
    return bubble


def confirm_carousel(repo: DrugRepository, drugs: list[Drug], base_url: str) -> dict:
    if len(drugs) == 1:
        return confirm_bubble(repo, drugs[0], base_url, "ใช่ยานี้ไหมคะ")
    return {"type": "carousel", "contents": [
        confirm_bubble(repo, d, base_url, f"เป็นไปได้ อันดับ {i}") for i, d in enumerate(drugs, 1)]}


# ---------- ต้อนรับ / วิธีใช้ ----------
def welcome_card(base_url: str) -> dict:
    base = base_url.rstrip("/")
    steps = [("ถ่ายรูปกล่อง ซอง หรือแผงยา", "ให้เห็นชื่อยาชัด ๆ ถ่ายทีละตัว"),
             ("กดยืนยันว่าใช่ยานั้น", "ระบบจะถามก่อนทุกครั้ง"),
             ("อ่าน ฟัง หรือพิมพ์ถามต่อ", "เช่น “กินตอนไหนดี” “ลืมกินทำยังไง”")]
    rows = [_box([_num(n, size=40), _box([_text(t, "lg", weight="bold"), _text(s, "sm", color=INK2)], flex=1)],
                 "horizontal", spacing="lg", margin="xl") for n, (t, s) in enumerate(steps, 1)]
    bubble = {
        "type": "bubble", "size": "giga",
        "body": _box([
            _text("เริ่มใช้ง่าย ๆ 3 ขั้น", "xl", weight="bold"),
            *rows,
            _box([_text("ข้อมูลเป็นความรู้เบื้องต้น ไม่ใช่คำวินิจฉัยของแพทย์ ไม่แน่ใจให้ถามเภสัชกร", "xs", color=INK2)],
                 margin="xl", paddingAll="md", backgroundColor=MINT, cornerRadius="12px"),
        ], paddingAll="xl"),
        "footer": _box([
            _capsule("ถ่ายรูปยา", _uri(CAMERA_URI)),
            _box([_capsule("เลือกรูป", _uri(CAMERA_ROLL_URI), "outline"),
                  _capsule("เลือกตามอาการ", _postback(pb(a="list"), "เลือกตามอาการ"), "outline")], "horizontal", spacing="sm"),
        ], spacing="sm", paddingAll="lg"),
    }
    if (RENDERS / "welcome.jpg").exists():
        bubble["hero"] = {"type": "image", "url": f"{base}/web/renders/welcome.jpg", "size": "full",
                          "aspectRatio": "20:13", "aspectMode": "cover", "backgroundColor": GREEN_D}
    return bubble


def not_found_card(base_url: str, read_text: str = "") -> dict:
    tips = ["ให้ชื่อยาอยู่กลางภาพ ตัวหนังสือชัด", "ถ่ายในที่สว่าง ไม่เบลอ ไม่มีแสงสะท้อน",
            "ถ่ายทีละ 1 ตัวยา", "ถ้าเป็นแผงยา ให้ถ่ายด้านที่มีชื่อยา"]
    body = [*_numbered(tips, "md")]
    if read_text:
        body.append(_text(f"ตัวหนังสือที่อ่านได้: {read_text[:120]}", "xs", color=INK2, margin="lg"))
    body.append(_panel("เม็ดยาเปล่าที่ไม่มีฉลาก", [_text("ระบบจะไม่เดา เพราะเม็ดยาหลายชนิดหน้าตาคล้ายกัน ให้ถามเภสัชกรนะคะ",
                                                       "md", margin="sm")], CREAM, AMBER_INK, "xl"))
    return {"type": "bubble", "size": "giga",
            "header": _head("ยังอ่านชื่อยาไม่ออก", "ลองถ่ายใหม่แบบนี้นะคะ", GREEN_L, GREEN_D, WHITE, "#D6F5E0", "#FFFFFF2E"),
            "body": _box(body, paddingAll="xl"),
            "footer": _box([_capsule("ถ่ายใหม่", _uri(CAMERA_URI)),
                            _capsule("พิมพ์ค้นหาบนเว็บ", _uri(base_url.rstrip("/") + "/"), "outline")],
                           spacing="sm", paddingAll="lg")}


# ---------- เลือกตามอาการ ----------
def catalog_carousel(repo: DrugRepository) -> dict:
    """หมวดยาตามอาการ ใบละหมวด กดชื่อยาเพื่อดูการ์ด"""
    bubbles = []
    for cat in repo.categories:
        drugs = [d for d in repo.all() if d.category == cat.id]
        if not drugs:
            continue
        color = CAT_COLOR.get(cat.id, GREEN)
        rows = [_box([
            _box([_text(_short(d), "md", weight="bold"), _text(d.what_is, "xs", color=INK2, maxLines=2)], flex=1),
            {"type": "text", "text": "›", "size": "xxl", "color": color, "weight": "bold", "flex": 0},
        ], "horizontal", paddingAll="md", cornerRadius="14px", backgroundColor=MINT, spacing="md", alignItems="center",
            action=_postback(pb(a="show", d=d.id), _short(d))) for d in drugs[:8]]
        bubbles.append({
            "type": "bubble", "size": "mega",
            "header": _box([_ring(180, 18, "#FFFFFF2E", offsetEnd="-60px", offsetTop="-60px"),
                            _text(f"{len(drugs)} รายการ", "sm", color="#FFFFFFD9", weight="bold"),
                            _text(cat.name_th, "xl", color=WHITE, weight="bold")],
                           background=_grad(color, _darken(color)), paddingAll="lg", paddingBottom="xl"),
            "body": _box(rows, spacing="sm", paddingAll="md"),
        })
    return {"type": "carousel", "contents": bubbles[:12]}
