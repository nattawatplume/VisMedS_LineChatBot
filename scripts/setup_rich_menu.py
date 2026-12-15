"""สร้างและติดตั้ง Rich Menu (เมนูปุ่มใหญ่ด้านล่างแชต) ให้บัญชี LINE

    python -m scripts.setup_rich_menu --image-only   # สร้างรูป assets/richmenu.jpg อย่างเดียว (JPEG เพราะ LINE รับไม่เกิน 1MB)
    python -m scripts.setup_rich_menu                # สร้างรูป + อัปโหลด + ตั้งเป็นเมนูหลักของทุกคน

ต้องตั้ง LINE_CHANNEL_ACCESS_TOKEN และ APP_BASE_URL ใน .env ก่อน
การรันแบบเต็มจะเปลี่ยนเมนูในบัญชี LINE จริงทันที (เมนูเก่าที่ตั้งเป็นค่าเริ่มต้นจะถูกแทน)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import shutil
import subprocess

from PIL import Image

from app.config import ROOT, get_settings

W, H = 2500, 1686
OUT = ROOT / "assets" / "richmenu.jpg"
WELCOME = ROOT / "web" / "renders" / "welcome.jpg"
CHROME = [shutil.which("chrome"), shutil.which("google-chrome"), shutil.which("chromium"),
          "C:/Program Files/Google/Chrome/Application/chrome.exe",
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def areas(base_url: str) -> list[dict]:
    """ตำแหน่งปุ่ม ต้องตรงกับ assets/richmenu.html: ซ้ายใหญ่ 0-1250 + ขวา 2x2"""
    base = base_url.rstrip("/")
    big = (0, 0, 1250, H)
    cells = [(1250, 0, 625, 843), (1875, 0, 625, 843), (1250, 843, 625, 843), (1875, 843, 625, 843)]
    actions = [
        {"type": "uri", "uri": "https://line.me/R/nv/camera/"},                          # ถ่ายรูปยา
        {"type": "uri", "uri": "https://line.me/R/nv/cameraRoll/single"},                # อัลบั้ม
        {"type": "postback", "data": "a=list", "displayText": "เลือกตามอาการ"},          # เลือกตามอาการ
        {"type": "uri", "uri": f"{base}/my"},                                            # ยาของฉัน
        {"type": "uri", "uri": "tel:1669"},                                              # ฉุกเฉิน
    ]
    return [{"bounds": {"x": x, "y": y, "width": w, "height": h}, "action": a}
            for (x, y, w, h), a in zip([big, *cells], actions)]


def _chrome() -> str:
    for c in CHROME:
        if c and Path(c).exists():
            return c
    sys.exit("ไม่พบ Google Chrome — ต้องใช้ Chrome ถ่ายภาพหน้า HTML (จัดวางภาษาไทยได้ถูกต้องกว่า Pillow)")


def shoot(html: Path, out: Path, w: int, h: int) -> Path:
    """ถ่ายภาพหน้า HTML ด้วย Chrome แบบ headless แล้วบันทึกเป็นไฟล์"""
    tmp = out.with_suffix(".shot.png")
    subprocess.run([_chrome(), "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={w},{h}", "--virtual-time-budget=8000", "--allow-file-access-from-files",
                    f"--screenshot={tmp}", html.as_uri()], check=True, capture_output=True, timeout=120)
    im = Image.open(tmp).convert("RGB").crop((0, 0, w, h))
    tmp.unlink()
    if out.suffix == ".jpg":
        im.save(out, quality=88, optimize=True)
    else:
        im.save(out, optimize=True)
    return out


def build_image(base_url: str, out: Path = OUT) -> Path:
    shoot(ROOT / "assets" / "welcome.html", WELCOME, 1040, 676)
    return shoot(ROOT / "assets" / "richmenu.html", out, W, H)


def rich_menu_body(base_url: str) -> dict:
    return {"size": {"width": W, "height": H}, "selected": True,
            "name": "vismeds-main-v4", "chatBarText": "เมนู VisMedS", "areas": areas(base_url)}


def install(base_url: str, token: str, image: Path) -> str:
    from linebot.v3.messaging import ApiClient, Configuration, MessagingApi, MessagingApiBlob, RichMenuRequest
    with ApiClient(Configuration(access_token=token)) as client:
        api, blob = MessagingApi(client), MessagingApiBlob(client)
        rid = api.create_rich_menu(RichMenuRequest.from_dict(rich_menu_body(base_url))).rich_menu_id
        blob.set_rich_menu_image(rid, body=image.read_bytes(), _headers={"Content-Type": "image/jpeg"})
        # ลบเมนูเก่าของบอทนี้ ไม่ให้ค้างในบัญชี
        for old in api.get_rich_menu_list().richmenus:
            if old.rich_menu_id != rid and old.name.startswith("vismeds-main"):
                api.delete_rich_menu(old.rich_menu_id)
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
