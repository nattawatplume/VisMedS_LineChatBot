"""การ์ด Flex Message ของบอท — ธีมเดียวกับเว็บ ("ตู้ยาประจำบ้าน" สีเขียวร้านยา)
ตัวใหญ่ คอนทราสต์สูง ไม่มีข้อความสีเทาอ่อน ปุ่มใหญ่
การ์ดยาแบ่งเป็น 3 ใบให้ปัดดู: ภาพรวม > วิธีใช้ > ข้อควรระวัง (อ่านทีละเรื่อง ไม่ยาวจนหลง)
ทุกฟังก์ชันคืน dict ตามสเปก Flex ของ LINE (ทดสอบได้โดยไม่ต้องต่อ LINE)
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

from app.drugs.repository import Drug, DrugRepository

GREEN, GREEN_D = "#0B7A55", "#075A3F"
INK, INK2 = "#0F2A22", "#2D4A40"
MINT, MINT2 = "#DCEFE5", "#EAF5EF"
AMBER, AMBER_BG = "#F2B705", "#FFF5D6"
RED, RED_BG, RED_INK = "#C42B2B", "#FDECEC", "#7A1414"
WHITE = "#FFFFFF"
CAT_COLOR = {"pain": "#2F5BD3", "cold": "#0E7C86", "stomach": "#3C7D22", "eye-mouth": "#0277BD", "skin": "#C4511A",
             "vitamin": "#9A6B00", "chronic": "#C42B2B", "mind": "#6A3FC4", "hygiene": "#00838F"}
FORM_NAME = {"tablet": "ยาเม็ด", "capsule": "แคปซูล", "liquid": "ยาน้ำ", "drops": "ยาหยอดตา",
             "tube": "ครีม เจล", "jar": "ยาหม่อง", "sachet": "ผงในซอง"}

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


def _button(label: str, action: dict, style: str = "primary", color: str | None = None) -> dict:
    btn = {"type": "button", "style": style, "height": "md", "action": {**action, "label": label[:40]}}
    if style == "primary":
        btn["color"] = color or GREEN
    return btn


def _postback(data: str, display: str | None = None) -> dict:
    a = {"type": "postback", "data": data}
    if display:
        a["displayText"] = display
    return a


def _uri(uri: str) -> dict:
    return {"type": "uri", "uri": uri}


def _pill(text: str, bg: str, ink: str) -> dict:
    return _box([_text(text, "sm", color=ink, weight="bold", wrap=False)], backgroundColor=bg, cornerRadius="xxl",
                paddingStart="md", paddingEnd="md", paddingTop="xs", paddingBottom="xs", flex=0)


def _bullets(items, color: str = INK, dot: str = GREEN) -> list:
    return [_box([_box([], width="9px", height="9px", cornerRadius="5px", backgroundColor=dot, flex=0, offsetTop="11px"),
                  _text(i, "md", color=color, flex=1)], "horizontal", spacing="md", margin="md") for i in items]


def _numbered(items) -> list:
    return [_box([_box([_text(str(n), "md", color=WHITE, weight="bold", align="center")], width="30px", height="30px",
                       cornerRadius="15px", backgroundColor=GREEN, justifyContent="center", flex=0),
                  _text(i, "lg", flex=1, weight="bold")], "horizontal", spacing="md", margin="lg")
            for n, i in enumerate(items, 1)]


def _panel(title: str, body: list, bg: str, ink: str = INK, margin: str = "xl") -> dict:
    return _box([_text(title, "lg", weight="bold", color=ink), *body], backgroundColor=bg, cornerRadius="lg",
                paddingAll="lg", margin=margin)


def _head(title: str, sub: str, bg: str, ink: str = WHITE) -> dict:
    return _box([_text(sub, "sm", color=ink, weight="bold"), _text(title, "xxl", color=ink, weight="bold")],
                backgroundColor=bg, paddingAll="xl", paddingBottom="lg")


def _short(drug: Drug) -> str:
    return drug.name_th.split(" (")[0]


def render_url(drug: Drug, base_url: str) -> str | None:
    """ภาพ 3 มิติของยา (สร้างจาก scripts/render_drug_images.py)"""
    if (RENDERS / f"{drug.id}.jpg").exists():
        return f"{base_url.rstrip('/')}/web/renders/{drug.id}.jpg"
    return None


def _hero(url: str | None, bg: str = MINT2) -> dict | None:
    if not url:
        return None
    return {"type": "image", "url": url, "size": "full", "aspectRatio": "4:3", "aspectMode": "cover", "backgroundColor": bg}


# ---------- การ์ดยา (3 ใบ) ----------
def drug_overview(repo: DrugRepository, drug: Drug, base_url: str) -> dict:
    cat = repo.category(drug.category)
    tags = [_pill(cat.name_th if cat else "ยา", MINT, GREEN_D),
            _pill("ยาตามแพทย์สั่ง", RED_BG, RED) if drug.rx else _pill("ซื้อได้ที่ร้านยา", MINT, GREEN_D)]
    body = [_box(tags, "horizontal", spacing="sm"),
            _text(drug.name_th, "xxl", weight="bold", margin="lg"),
            _text(f"ตัวยา: {drug.generic}", "sm", color=INK2, weight="bold"),
            _text(drug.about or drug.what_is, "md", margin="lg")]
    if drug.rx:
        body.append(_panel("กินตามที่แพทย์สั่งเท่านั้น", [_text("ห้ามเพิ่ม ลด หรือหยุดยาเอง", "md", color=RED_INK)],
                           RED_BG, RED_INK, "lg"))
    body.append(_text("ปัดการ์ดไปทางซ้าย เพื่อดูวิธีใช้และข้อควรระวัง", "sm", color=GREEN_D, weight="bold", margin="xl"))
    footer = []
    if repo.audio_file(drug):
        footer.append(_button("ฟังข้อมูลยานี้", _postback(pb(a="audio", d=drug.id), "ขอฟังวิธีใช้")))
    footer.append(_button("อ่านตัวใหญ่ ดูภาพ 3 มิติ", _uri(repo.page_url(drug, base_url)),
                          "secondary" if footer else "primary"))
    bubble = {"type": "bubble", "size": "giga",
              "body": _box(body, paddingAll="xl"),
              "footer": _box(footer, spacing="sm", paddingAll="lg")}
    if hero := _hero(render_url(drug, base_url) or (repo.image_url(drug, base_url) if drug.image else None)):
        bubble["hero"] = hero
    return bubble


def drug_howto(drug: Drug) -> dict:
    body = []
    if drug.rx:
        body.append(_text("ขนาดยาให้ดูตามฉลากที่แพทย์หรือเภสัชกรเขียนให้คุณ", "md", weight="bold", color=GREEN_D))
    body += _numbered(drug.usage)
    if drug.missed_dose:
        body.append(_panel("ถ้าลืมกินยา", [_text(drug.missed_dose, "md", margin="sm")], MINT2))
    if drug.storage:
        body.append(_panel("เก็บยาอย่างไร", [_text(drug.storage, "md", margin="sm")], MINT2, margin="md"))
    if drug.indications:
        body.append(_text("ใช้รักษา", "lg", weight="bold", margin="xl"))
        body += _bullets(drug.indications)
    return {"type": "bubble", "size": "giga",
            "header": _head("วิธีใช้", _short(drug), GREEN),
            "body": _box(body, paddingAll="xl")}


def drug_caution(drug: Drug) -> dict:
    body = [_text("ข้อควรระวัง", "lg", weight="bold"), *_bullets(drug.warnings, dot="#B98900")]
    if drug.avoid_if:
        body += [_text("ใครไม่ควรใช้ หรือต้องถามก่อน", "lg", weight="bold", margin="xl"), *_bullets(drug.avoid_if, dot="#B98900")]
    if drug.side_effects:
        body += [_text("อาการข้างเคียงที่อาจเจอ", "lg", weight="bold", margin="xl"), *_bullets(drug.side_effects, dot="#B98900")]
    if drug.see_doctor:
        body.append(_panel("ไปพบแพทย์ทันที ถ้ามีอาการ", _bullets(drug.see_doctor, RED_INK, RED), RED_BG, RED_INK))
    return {"type": "bubble", "size": "giga",
            "header": _head("ข้อควรระวัง", _short(drug), AMBER, INK),
            "body": _box(body, paddingAll="xl", backgroundColor=AMBER_BG),
            "footer": _box([_button("โทร 1669 ฉุกเฉิน", _uri("tel:1669"), color=RED),
                            _button("ถามเรื่องยานี้", _postback(pb(a="ask", d=drug.id), "ขอถามเรื่องยานี้"), "secondary")],
                           spacing="sm", paddingAll="lg", backgroundColor=AMBER_BG)}


def drug_card(repo: DrugRepository, drug: Drug, base_url: str) -> dict:
    """การ์ดข้อมูลยาเต็ม: carousel 3 ใบ"""
    return {"type": "carousel", "contents": [drug_overview(repo, drug, base_url), drug_howto(drug), drug_caution(drug)]}


# ---------- ถามยืนยัน ----------
def confirm_bubble(repo: DrugRepository, drug: Drug, base_url: str, question: str) -> dict:
    """มีรูปยาให้เทียบกับของจริงในมือ (รูปถ่ายจริงก่อน ไม่มีจึงใช้ภาพ 3 มิติ)"""
    bubble = {
        "type": "bubble", "size": "mega",
        "body": _box([
            _pill(question, MINT, GREEN_D),
            _text(drug.name_th, "xl", weight="bold", margin="lg"),
            _text(f"ตัวยา: {drug.generic}", "sm", color=INK2),
            _text("เทียบชื่อกับฉลากบนกล่องหรือซองในมือก่อนกดนะคะ", "md", margin="lg"),
        ], paddingAll="xl"),
        "footer": _box([
            _button("ใช่ ยานี้", _postback(pb(a="yes", d=drug.id), f"ใช่ {drug.name_th}")),
            _button("ไม่ใช่", _postback(pb(a="no"), "ไม่ใช่ยานี้"), "secondary"),
        ], spacing="sm", paddingAll="lg"),
    }
    url = repo.image_url(drug, base_url) if drug.image else render_url(drug, base_url)
    if hero := _hero(url, WHITE):
        hero["aspectMode"] = "fit"
        bubble["hero"] = hero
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
    rows = [_box([
        _box([_text(str(n), "lg", color=WHITE, weight="bold", align="center")], width="40px", height="40px",
             cornerRadius="20px", backgroundColor=GREEN, justifyContent="center", flex=0),
        _box([_text(t, "lg", weight="bold"), _text(s, "sm", color=INK2)], flex=1),
    ], "horizontal", spacing="lg", margin="xl") for n, (t, s) in enumerate(steps, 1)]
    bubble = {
        "type": "bubble", "size": "giga",
        "body": _box([
            _text("ยาในมือคุณ คือยาอะไร", "xxl", weight="bold"),
            _text("VisMedS อ่านฉลากยาให้ บอกวิธีใช้แบบตัวใหญ่ และอ่านออกเสียงได้", "md", color=INK2, margin="sm"),
            *rows,
            _box([_text("ข้อมูลเป็นความรู้เบื้องต้น ไม่ใช่คำวินิจฉัยของแพทย์ ไม่แน่ใจให้ถามเภสัชกร", "xs", color=INK2)],
                 margin="xl", paddingAll="md", backgroundColor=MINT2, cornerRadius="md"),
        ], paddingAll="xl"),
        "footer": _box([
            _button("ถ่ายรูปยา", _uri(CAMERA_URI)),
            _box([_button("เลือกรูป", _uri(CAMERA_ROLL_URI), "secondary"),
                  _button("เลือกตามอาการ", _postback(pb(a="list"), "เลือกตามอาการ"), "secondary")], "horizontal", spacing="sm"),
        ], spacing="sm", paddingAll="lg"),
    }
    if (RENDERS / "welcome.jpg").exists():
        bubble["hero"] = {"type": "image", "url": f"{base}/web/renders/welcome.jpg", "size": "full",
                          "aspectRatio": "20:13", "aspectMode": "cover", "backgroundColor": MINT2}
    return bubble


def not_found_card(base_url: str, read_text: str = "") -> dict:
    tips = ["ให้ชื่อยาอยู่กลางภาพ ตัวหนังสือชัด", "ถ่ายในที่สว่าง ไม่เบลอ ไม่มีแสงสะท้อน",
            "ถ่ายทีละ 1 ตัวยา", "ถ้าเป็นแผงยา ให้ถ่ายด้านที่มีชื่อยา"]
    body = [_text("ยังอ่านชื่อยาไม่ออก", "xl", weight="bold"),
            _text("ลองถ่ายใหม่แบบนี้นะคะ", "md", color=INK2, margin="sm"), *_numbered(tips)]
    if read_text:
        body.append(_text(f"ตัวหนังสือที่อ่านได้: {read_text[:120]}", "xs", color=INK2, margin="lg"))
    body.append(_panel("เม็ดยาเปล่าที่ไม่มีฉลาก", [_text("ระบบจะไม่เดา เพราะเม็ดยาหลายชนิดหน้าตาคล้ายกัน ให้ถามเภสัชกรนะคะ",
                                                       "md", margin="sm")], AMBER_BG))
    return {"type": "bubble", "size": "giga",
            "body": _box(body, paddingAll="xl"),
            "footer": _box([_button("ถ่ายใหม่", _uri(CAMERA_URI)),
                            _button("พิมพ์ค้นหาบนเว็บ", _uri(base_url.rstrip("/") + "/"), "secondary")],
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
            _box([_text(d.name_th.split(" (")[0], "md", weight="bold"),
                  _text(d.what_is, "xs", color=INK2, maxLines=2)], flex=1),
            _text("›", "xl", color=color, flex=0, gravity="center", weight="bold"),
        ], "horizontal", paddingAll="md", cornerRadius="md", backgroundColor=MINT2, spacing="sm",
            action=_postback(pb(a="show", d=d.id), d.name_th)) for d in drugs[:8]]
        bubbles.append({
            "type": "bubble", "size": "mega",
            "header": _box([_text(f"{len(drugs)} รายการ", "sm", color=WHITE, weight="bold"),
                            _text(cat.name_th, "xl", color=WHITE, weight="bold")], backgroundColor=color, paddingAll="lg"),
            "body": _box(rows, spacing="sm", paddingAll="md"),
        })
    return {"type": "carousel", "contents": bubbles[:12]}
