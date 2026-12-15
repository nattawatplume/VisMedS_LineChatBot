"""การ์ด Flex Message ของบอท — ออกแบบให้ผู้สูงอายุอ่านง่าย: ตัวใหญ่ คอนทราสต์สูง ปุ่มใหญ่
ทุกฟังก์ชันคืน dict ตามสเปก Flex ของ LINE (ทดสอบได้โดยไม่ต้องต่อ LINE)
"""
from __future__ import annotations

from urllib.parse import urlencode

from app.drugs.repository import Drug, DrugRepository

# สี (ผ่าน WCAG AA กับพื้นหลังที่ใช้)
PRIMARY = "#0F766E"      # เขียวอมฟ้า ปุ่มหลัก
INK = "#111827"
MUTED = "#4B5563"
WARN_BG = "#FFF4E5"
WARN_INK = "#9A3412"
RX_BG = "#FEE2E2"
RX_INK = "#991B1B"
SOFT_BG = "#F0FDFA"

CAMERA_URI = "https://line.me/R/nv/camera/"
CAMERA_ROLL_URI = "https://line.me/R/nv/cameraRoll/single"


def pb(**data: str) -> str:
    return urlencode(data)


def _text(text: str, size: str = "lg", **kw) -> dict:
    return {"type": "text", "text": text, "size": size, "wrap": True, "color": kw.pop("color", INK), **kw}


def _section(title: str, items, color: str = INK) -> dict:
    return {
        "type": "box", "layout": "vertical", "spacing": "sm", "margin": "xl",
        "contents": [_text(title, "lg", weight="bold", color=color),
                     *[_text(f"• {i}", "md", color=color) for i in items]],
    }


def _button(label: str, action: dict, style: str = "primary") -> dict:
    btn = {"type": "button", "style": style, "height": "md", "action": {**action, "label": label[:40]}}
    if style == "primary":
        btn["color"] = PRIMARY
    return btn


def _postback(data: str, display: str | None = None) -> dict:
    a = {"type": "postback", "data": data}
    if display:
        a["displayText"] = display
    return a


def _uri(uri: str) -> dict:
    return {"type": "uri", "uri": uri}


def _hero(repo: DrugRepository, drug: Drug, base_url: str) -> dict | None:
    if not drug.image:
        return None
    return {"type": "image", "url": repo.image_url(drug, base_url), "size": "full",
            "aspectRatio": "4:3", "aspectMode": "fit", "backgroundColor": "#FFFFFF"}


def _tag(text: str, bg: str, ink: str) -> dict:
    return {"type": "box", "layout": "vertical", "backgroundColor": bg, "cornerRadius": "md",
            "paddingStart": "md", "paddingEnd": "md", "paddingTop": "xs", "paddingBottom": "xs",
            "flex": 0, "contents": [_text(text, "sm", color=ink, weight="bold", wrap=False)]}


def drug_card(repo: DrugRepository, drug: Drug, base_url: str) -> dict:
    """การ์ดข้อมูลยาเต็ม"""
    cat = repo.category(drug.category)
    tags = [_tag(cat.name_th if cat else "ยา", SOFT_BG, PRIMARY)]
    if drug.rx:
        tags.append(_tag("ยาตามแพทย์สั่ง", RX_BG, RX_INK))

    body = [
        {"type": "box", "layout": "horizontal", "spacing": "sm", "contents": tags},
        _text(drug.name_th, "xl", weight="bold", margin="md"),
        _text(drug.generic, "sm", color=MUTED),
        _text(drug.what_is, "lg", margin="lg"),
        _section("ใช้รักษา", drug.indications),
        _section("วิธีใช้", drug.usage),
        {"type": "box", "layout": "vertical", "margin": "xl", "paddingAll": "lg",
         "backgroundColor": WARN_BG, "cornerRadius": "lg", "spacing": "sm",
         "contents": [_text("ข้อควรระวัง", "lg", weight="bold", color=WARN_INK),
                      *[_text(f"• {w}", "md", color=WARN_INK) for w in drug.warnings]]},
    ]
    if drug.about:
        body.insert(4, _text(drug.about, "md", margin="md"))
    if drug.see_doctor:
        body.append({"type": "box", "layout": "vertical", "margin": "lg", "paddingAll": "lg",
                     "backgroundColor": RX_BG, "cornerRadius": "lg", "spacing": "sm",
                     "contents": [_text("ไปพบแพทย์ทันที ถ้ามีอาการเหล่านี้", "lg", weight="bold", color=RX_INK),
                                  *[_text(f"• {w}", "md", color=RX_INK) for w in drug.see_doctor]]})
    if not drug.verified:
        body.append(_text("ข้อมูลนี้อยู่ระหว่างรอเภสัชกรตรวจสอบ", "xs", color=MUTED, margin="lg"))
    body.append(_text(repo.disclaimer, "xs", color=MUTED, margin="sm"))

    footer = []
    if repo.audio_file(drug):
        footer.append(_button("ฟังวิธีใช้", _postback(pb(a="audio", d=drug.id), "ขอฟังวิธีใช้")))
    footer.append(_button("ดูแบบตัวใหญ่บนเว็บ", _uri(repo.page_url(drug, base_url)),
                          "primary" if not footer else "secondary"))
    footer.append(_button("ถามเรื่องยานี้", _postback(pb(a="ask", d=drug.id), "ขอถามเรื่องยานี้"),
                          "secondary"))

    bubble = {"type": "bubble", "size": "giga",
              "body": {"type": "box", "layout": "vertical", "paddingAll": "xl", "contents": body},
              "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": footer}}
    if hero := _hero(repo, drug, base_url):
        bubble["hero"] = hero
    return bubble


def confirm_bubble(repo: DrugRepository, drug: Drug, base_url: str, question: str) -> dict:
    """การ์ดถามยืนยัน — มีรูปยาให้เทียบกับของจริงในมือ"""
    bubble = {
        "type": "bubble", "size": "mega",
        "body": {"type": "box", "layout": "vertical", "paddingAll": "xl", "spacing": "md", "contents": [
            _text(question, "md", color=MUTED),
            _text(drug.name_th, "xl", weight="bold"),
            _text(drug.generic, "sm", color=MUTED),
            _text("ลองเทียบชื่อกับฉลากบนกล่องหรือซองอีกครั้งนะคะ", "sm", color=MUTED, margin="md"),
        ]},
        "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": [
            _button("ใช่ ยานี้", _postback(pb(a="yes", d=drug.id), f"ใช่ {drug.name_th}")),
            _button("ไม่ใช่", _postback(pb(a="no"), "ไม่ใช่ยานี้"), "secondary"),
        ]},
    }
    if hero := _hero(repo, drug, base_url):
        bubble["hero"] = hero
    return bubble


def confirm_carousel(repo: DrugRepository, drugs: list[Drug], base_url: str) -> dict:
    if len(drugs) == 1:
        return confirm_bubble(repo, drugs[0], base_url, "ดูเหมือนจะเป็นยานี้ ใช่ไหมคะ?")
    return {"type": "carousel", "contents": [
        confirm_bubble(repo, d, base_url, f"เป็นไปได้ อันดับ {i}") for i, d in enumerate(drugs, 1)]}


def welcome_card(base_url: str) -> dict:
    steps = [("1", "ถ่ายรูปกล่อง ซอง หรือแผงยา", "ให้เห็นชื่อยาชัด ๆ"),
             ("2", "กดยืนยันว่าใช่ยานั้น", "บอทจะถามก่อนทุกครั้ง"),
             ("3", "อ่านหรือฟังวิธีใช้", "ถามเพิ่มได้ด้วยการพิมพ์")]
    rows = [{"type": "box", "layout": "horizontal", "spacing": "lg", "margin": "lg", "contents": [
        {"type": "box", "layout": "vertical", "width": "44px", "height": "44px", "cornerRadius": "22px",
         "backgroundColor": PRIMARY, "justifyContent": "center", "alignItems": "center", "flex": 0,
         "contents": [_text(n, "xl", color="#FFFFFF", weight="bold", align="center")]},
        {"type": "box", "layout": "vertical", "contents": [
            _text(title, "lg", weight="bold"), _text(sub, "sm", color=MUTED)]},
    ]} for n, title, sub in steps]
    return {
        "type": "bubble", "size": "giga",
        "header": {"type": "box", "layout": "vertical", "backgroundColor": PRIMARY, "paddingAll": "xl",
                   "contents": [_text("VisMedS", "xxl", color="#FFFFFF", weight="bold"),
                                _text("ผู้ช่วยดูข้อมูลยา อ่านง่าย ฟังได้", "md", color="#FFFFFF")]},
        "body": {"type": "box", "layout": "vertical", "paddingAll": "xl", "contents": [
            _text("ใช้ง่าย ๆ 3 ขั้นตอน", "lg", weight="bold"), *rows,
            _text("ข้อมูลเป็นความรู้เบื้องต้น ไม่ใช่คำแนะนำทางการแพทย์", "xs", color=MUTED, margin="xl")]},
        "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": [
            _button("ถ่ายรูปยา", _uri(CAMERA_URI)),
            _button("เลือกรูปจากอัลบั้ม", _uri(CAMERA_ROLL_URI), "secondary"),
            _button("ค้นหายาบนเว็บ", _uri(base_url.rstrip("/") + "/"), "secondary"),
        ]},
    }


def not_found_card(base_url: str, read_text: str = "") -> dict:
    body = [
        _text("ยังอ่านชื่อยาไม่ออก", "xl", weight="bold"),
        _text("ลองถ่ายใหม่แบบนี้นะคะ", "lg", margin="lg"),
        _text("• ให้ชื่อยาอยู่กลางภาพ ตัวหนังสือชัด", "md"),
        _text("• ถ่ายในที่สว่าง ไม่เบลอ ไม่มีแสงสะท้อน", "md"),
        _text("• ถ่ายทีละ 1 ตัวยา", "md"),
        _text("• ถ้าเป็นแผงยา ให้ถ่ายด้านที่มีชื่อยา", "md"),
    ]
    if read_text:
        body.append(_text(f"ตัวหนังสือที่อ่านได้: {read_text[:120]}", "xs", color=MUTED, margin="lg"))
    body.append(_text("ถ้าเป็นเม็ดยาเปล่าที่ไม่มีฉลาก กรุณาถามเภสัชกรนะคะ", "sm", color=WARN_INK, margin="lg"))
    return {
        "type": "bubble", "size": "giga",
        "body": {"type": "box", "layout": "vertical", "paddingAll": "xl", "spacing": "sm", "contents": body},
        "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": [
            _button("ถ่ายใหม่", _uri(CAMERA_URI)),
            _button("พิมพ์ค้นหาบนเว็บ", _uri(base_url.rstrip("/") + "/"), "secondary"),
        ]},
    }


def catalog_carousel(repo: DrugRepository) -> dict:
    """รายชื่อยาที่รู้จัก แยกตามหมวด — กดชื่อยาเพื่อดูการ์ด"""
    bubbles = []
    for cat in repo.categories:
        drugs = [d for d in repo.all() if d.category == cat.id]
        if not drugs:
            continue
        rows = [{"type": "box", "layout": "horizontal", "paddingAll": "md", "cornerRadius": "md",
                 "backgroundColor": SOFT_BG, "action": _postback(pb(a="show", d=d.id), d.name_th),
                 "contents": [_text(d.name_th, "md", flex=1), _text("›", "lg", color=PRIMARY, flex=0)]}
                for d in drugs[:10]]
        bubbles.append({
            "type": "bubble", "size": "mega",
            "header": {"type": "box", "layout": "vertical", "paddingAll": "lg", "backgroundColor": PRIMARY,
                       "contents": [_text(cat.name_th, "lg", color="#FFFFFF",
                                          weight="bold")]},
            "body": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": rows},
        })
    return {"type": "carousel", "contents": bubbles[:12]}
