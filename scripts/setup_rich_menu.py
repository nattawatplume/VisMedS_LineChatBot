"""สร้างและติดตั้ง Rich Menu (เมนูปุ่มใหญ่ด้านล่างแชต) ให้บัญชี LINE

    python -m scripts.setup_rich_menu --image-only   # สร้างรูป assets/richmenu.png อย่างเดียว
    python -m scripts.setup_rich_menu                # สร้างรูป + อัปโหลด + ตั้งเป็นเมนูหลักของทุกคน

ต้องตั้ง LINE_CHANNEL_ACCESS_TOKEN และ APP_BASE_URL ใน .env ก่อน
การรันแบบเต็มจะเปลี่ยนเมนูในบัญชี LINE จริงทันที (เมนูเก่าที่ตั้งเป็นค่าเริ่มต้นจะถูกแทน)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.config import ROOT, get_settings

W, H = 2500, 1686
COLS, ROWS = 3, 2
OUT = ROOT / "assets" / "richmenu.png"

THAI_FONTS = [  # Windows / macOS / Linux (fonts-thai-tlwg)
    "C:/Windows/Fonts/LeelaUIb.ttf", "C:/Windows/Fonts/leelawdb.ttf", "C:/Windows/Fonts/tahomabd.ttf",
    "/System/Library/Fonts/Supplemental/Thonburi.ttc", "/usr/share/fonts/truetype/tlwg/Loma-Bold.ttf",
]

# สีเดียวกับเว็บ (ธีมซองยา): ปุ่มหลักสีเหลืองสติกเกอร์ ปุ่มอื่นพื้นขาว ฉุกเฉินสีแดง
INK, TEAL, PAPER, STICKER, RX, GROUND = "#0E2A2B", "#0B6E66", "#FFFFFF", "#FFD23F", "#B8222B", "#0E2A2B"


def tiles(base_url: str) -> list[dict]:
    base = base_url.rstrip("/")
    return [
        {"icon": "camera", "title": "ถ่ายรูปยา", "sub": "ให้เห็นชื่อยาชัด ๆ", "bg": STICKER, "fg": INK, "ic": INK,
         "action": {"type": "uri", "uri": "https://line.me/R/nv/camera/"}},
        {"icon": "album", "title": "ส่งรูปจากอัลบั้ม", "sub": "รูปที่ถ่ายไว้แล้ว", "bg": PAPER, "fg": INK, "ic": TEAL,
         "action": {"type": "uri", "uri": "https://line.me/R/nv/cameraRoll/single"}},
        {"icon": "pill", "title": "ยาที่รู้จัก", "sub": "ดูรายชื่อตามหมวด", "bg": PAPER, "fg": INK, "ic": TEAL,
         "action": {"type": "postback", "data": "a=list", "displayText": "ยาที่รู้จัก"}},
        {"icon": "search", "title": "ค้นหายา", "sub": "เปิดเว็บ ตัวหนังสือใหญ่", "bg": PAPER, "fg": INK, "ic": TEAL,
         "action": {"type": "uri", "uri": f"{base}/"}},
        {"icon": "help", "title": "วิธีใช้งาน", "sub": "ใช้ยังไง ดูตรงนี้", "bg": PAPER, "fg": INK, "ic": TEAL,
         "action": {"type": "message", "text": "วิธีใช้งาน"}},
        {"icon": "cross", "title": "ฉุกเฉิน 1669", "sub": "กดเพื่อโทรทันที", "bg": RX, "fg": PAPER, "ic": PAPER,
         "action": {"type": "uri", "uri": "tel:1669"}},
    ]


def _font(paths: list[str], size: int):
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return None


def _fit(text: str, max_w: int, start: int):
    """ลดขนาดฟอนต์จนข้อความกว้างไม่เกิน max_w"""
    size = start
    while size > 40:
        f = _font(THAI_FONTS, size)
        if f.getlength(text) <= max_w:
            return f
        size -= 6
    return _font(THAI_FONTS, size)


def _icon(name: str, px: int, color: str) -> Image.Image:
    """ไอคอนเส้นชุดเดียวกับเว็บ วาดในกริด 24 หน่วยที่ความละเอียด 4 เท่าแล้วย่อ ให้ขอบเนียน"""
    ss = 4
    s = px * ss / 24
    im = Image.new("RGBA", (px * ss, px * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = round(2.1 * s)
    P = lambda *pts: [(x * s, y * s) for x, y in pts]
    def circle(cx, cy, r):
        d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], outline=color, width=w)
    def line(*pts, closed=False):
        pts = P(*pts)
        if closed:
            pts.append(pts[0])
        d.line(pts, fill=color, width=w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=color)
    if name == "camera":
        line((3.5, 8), (7, 8), (9, 5), (15, 5), (17, 8), (20.5, 8), (20.5, 19), (3.5, 19), closed=True)
        circle(12, 13, 3.6)
    elif name == "album":
        d.rounded_rectangle([3 * s, 4.5 * s, 21 * s, 19.5 * s], radius=2 * s, outline=color, width=w)
        circle(8.5, 9.5, 1.6)
        line((4.6, 16.6), (9, 12.5), (13.5, 16), (16.5, 13.5), (19.4, 16.2))
    elif name == "pill":
        cap = Image.new("RGBA", im.size, (0, 0, 0, 0))
        c = ImageDraw.Draw(cap)
        c.rounded_rectangle([3 * s, 8.2 * s, 21 * s, 15.8 * s], radius=3.8 * s, outline=color, width=w)
        c.line([(12 * s, 8.2 * s), (12 * s, 15.8 * s)], fill=color, width=w)
        im.alpha_composite(cap.rotate(45, resample=Image.Resampling.BICUBIC, center=(12 * s, 12 * s)))
    elif name == "search":
        circle(10.5, 10.5, 6.5)
        line((15.5, 15.5), (20.5, 20.5))
    elif name == "help":
        circle(12, 12, 9.2)
        d.arc([9 * s, 6.5 * s, 15 * s, 12.5 * s], start=180, end=60, fill=color, width=w)
        line((13.5, 11.9), (12, 13.2), (12, 14.2))
        d.ellipse([10.8 * s, 16.2 * s, 13.2 * s, 18.6 * s], fill=color)
    elif name == "cross":
        circle(12, 12, 9.2)
        d.rectangle([10.3 * s, 6.8 * s, 13.7 * s, 17.2 * s], fill=color)
        d.rectangle([6.8 * s, 10.3 * s, 17.2 * s, 13.7 * s], fill=color)
    return im.resize((px, px), Image.Resampling.LANCZOS)


def build_image(base_url: str, out: Path = OUT) -> Path:
    if _font(THAI_FONTS, 20) is None:
        sys.exit("ไม่พบฟอนต์ภาษาไทย ติดตั้ง fonts-thai-tlwg หรือรันบน Windows/macOS")
    img = Image.new("RGBA", (W, H), GROUND)
    d = ImageDraw.Draw(img)
    tw, th = W // COLS, H // ROWS
    gap = 16
    for i, t in enumerate(tiles(base_url)):
        x, y = (i % COLS) * tw, (i // COLS) * th
        d.rounded_rectangle([x + gap, y + gap, x + tw - gap, y + th - gap], radius=44, fill=t["bg"])
        cx = x + tw // 2
        inner = tw - 2 * gap - 100
        ic = _icon(t["icon"], 250, t["ic"])
        img.alpha_composite(ic, (cx - ic.width // 2, y + 215 - ic.height // 2))
        d.text((cx, y + 485), t["title"], font=_fit(t["title"], inner, 132), anchor="mm", fill=t["fg"])
        sub_col = "#3A5250" if t["bg"] != RX else "#FDE2E2"
        d.text((cx, y + 640), t["sub"], font=_fit(t["sub"], inner, 72), anchor="mm", fill=sub_col)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, optimize=True)
    return out


def rich_menu_body(base_url: str) -> dict:
    tw, th = W // COLS, H // ROWS
    return {
        "size": {"width": W, "height": H}, "selected": True,
        "name": "vismeds-main", "chatBarText": "เมนู VisMedS",
        "areas": [{"bounds": {"x": (i % COLS) * tw, "y": (i // COLS) * th, "width": tw, "height": th},
                   "action": t["action"]} for i, t in enumerate(tiles(base_url))],
    }


def install(base_url: str, token: str, image: Path) -> str:
    from linebot.v3.messaging import ApiClient, Configuration, MessagingApi, MessagingApiBlob, RichMenuRequest
    with ApiClient(Configuration(access_token=token)) as client:
        api, blob = MessagingApi(client), MessagingApiBlob(client)
        rid = api.create_rich_menu(RichMenuRequest.from_dict(rich_menu_body(base_url))).rich_menu_id
        blob.set_rich_menu_image(rid, body=image.read_bytes(), _headers={"Content-Type": "image/png"})
        api.set_default_rich_menu(rid)
        return rid


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image-only", action="store_true")
    args = ap.parse_args()
    s = get_settings()
    path = build_image(s.app_base_url)
    print(f"สร้างรูปแล้ว: {path} ({path.stat().st_size // 1024} KB)")
    if args.image_only:
        return
    if not s.line_channel_access_token:
        sys.exit("ยังไม่ได้ตั้ง LINE_CHANNEL_ACCESS_TOKEN")
    print("ติดตั้ง rich menu แล้ว id =", install(s.app_base_url, s.line_channel_access_token, path))


if __name__ == "__main__":
    main()
