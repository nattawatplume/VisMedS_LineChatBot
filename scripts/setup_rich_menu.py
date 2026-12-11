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
EMOJI_FONTS = ["C:/Windows/Fonts/seguiemj.ttf", "/System/Library/Fonts/Apple Color Emoji.ttc",
               "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"]


def tiles(base_url: str) -> list[dict]:
    base = base_url.rstrip("/")
    return [
        {"emoji": "📷", "title": "ถ่ายรูปยา", "sub": "ให้เห็นชื่อยาชัด ๆ", "bg": "#0F766E",
         "action": {"type": "uri", "uri": "https://line.me/R/nv/camera/"}},
        {"emoji": "🖼️", "title": "ส่งรูปจากอัลบั้ม", "sub": "รูปที่ถ่ายไว้แล้ว", "bg": "#115E59",
         "action": {"type": "uri", "uri": "https://line.me/R/nv/cameraRoll/single"}},
        {"emoji": "💊", "title": "ยาที่รู้จัก", "sub": "ดูรายชื่อตามหมวด", "bg": "#134E4A",
         "action": {"type": "postback", "data": "a=list", "displayText": "ยาที่รู้จัก"}},
        {"emoji": "🔎", "title": "ค้นหายา", "sub": "เปิดหน้าเว็บ ตัวใหญ่", "bg": "#1E3A5F",
         "action": {"type": "uri", "uri": f"{base}/"}},
        {"emoji": "❓", "title": "วิธีใช้งาน", "sub": "ใช้ยังไง ดูตรงนี้", "bg": "#334155",
         "action": {"type": "message", "text": "วิธีใช้งาน"}},
        {"emoji": "🚑", "title": "ฉุกเฉิน 1669", "sub": "กดเพื่อโทรทันที", "bg": "#B91C1C",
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


def _emoji_img(char: str, px: int):
    """วาดอีโมจิสีที่ขนาดที่ฟอนต์รองรับ (109) แล้วขยาย"""
    f = _font(EMOJI_FONTS, 109)
    if f is None:
        return None
    tmp = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((80, 80), char, font=f, anchor="mm", embedded_color=True)
    box = tmp.getbbox()
    if not box:
        return None
    tmp = tmp.crop(box)
    scale = px / max(tmp.size)
    return tmp.resize((int(tmp.width * scale), int(tmp.height * scale)), Image.Resampling.LANCZOS)


def build_image(base_url: str, out: Path = OUT) -> Path:
    if _font(THAI_FONTS, 20) is None:
        sys.exit("ไม่พบฟอนต์ภาษาไทย ติดตั้ง fonts-thai-tlwg หรือรันบน Windows/macOS")
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    tw, th = W // COLS, H // ROWS
    gap = 14
    for i, t in enumerate(tiles(base_url)):
        x, y = (i % COLS) * tw, (i // COLS) * th
        d.rounded_rectangle([x + gap, y + gap, x + tw - gap, y + th - gap], radius=48, fill=t["bg"])
        cx = x + tw // 2
        inner = tw - 2 * gap - 90
        if (em := _emoji_img(t["emoji"], 230)) is not None:
            img.paste(em, (cx - em.width // 2, y + 210 - em.height // 2), em)
        d.text((cx, y + 470), t["title"], font=_fit(t["title"], inner, 140), anchor="mm", fill="#FFFFFF")
        d.text((cx, y + 640), t["sub"], font=_fit(t["sub"], inner, 76), anchor="mm", fill="#D1FAE5")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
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
