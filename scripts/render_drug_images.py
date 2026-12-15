"""สร้างภาพ 3 มิติของยาทุกตัว (และภาพรูปแบบยา 7 แบบ) จากโมเดล three.js ตัวเดียวกับหน้าเว็บ
ใช้เป็นรูปหลักบนการ์ด LINE และในเมนู — ยาที่ไม่มีรูปถ่ายก็ได้ภาพสวยเหมือนกันทุกตัว

    python -m scripts.render_drug_images        # แล้วเปิด http://localhost:8091/ ในเบราว์เซอร์ที่มี WebGL
ภาพจะถูกบันทึกที่ web/renders/<id>.jpg (และ form-<form>.png แบบพื้นใส) แล้วปิดสคริปต์ด้วย Ctrl+C
"""
from __future__ import annotations

import io
import json
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from PIL import Image

from app.config import ROOT
from app.drugs.repository import DrugRepository

WEB, OUT = ROOT / "web", ROOT / "web" / "renders"
PAGE = ROOT / "scripts" / "render_page.html"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def do_GET(self):  # noqa: N802
        path = urlparse(self.path).path
        if path == "/":
            return self._send(PAGE.read_bytes(), "text/html; charset=utf-8")
        if path == "/api/drugs":
            repo = DrugRepository(ROOT / "data" / "drugs.json")
            body = {"categories": [c.__dict__ for c in repo.categories], "forms": repo.forms,
                    "drugs": [d.to_dict() for d in repo.all()]}
            return self._send(json.dumps(body, ensure_ascii=False).encode(), "application/json")
        if path.startswith("/web/"):
            return super().do_GET()
        self.send_error(404)

    def do_POST(self):  # noqa: N802
        name = parse_qs(urlparse(self.path).query).get("name", [""])[0]
        if not re.fullmatch(r"[a-z0-9-]+", name):
            return self.send_error(400)
        im = Image.open(io.BytesIO(self.rfile.read(int(self.headers["Content-Length"]))))
        OUT.mkdir(parents=True, exist_ok=True)
        if name.startswith("form-"):           # ภาพพื้นใส ไว้วางบนเมนู
            im.save(OUT / f"{name}.png", optimize=True)
        else:                                   # การ์ด LINE ต้องเป็น JPEG/PNG ไม่เกิน 10MB, 4:3
            im.convert("RGB").resize((1200, 900), Image.Resampling.LANCZOS).save(OUT / f"{name}.jpg", quality=86, optimize=True)
        print("saved", name)
        self._send(b"ok", "text/plain")

    def _send(self, body: bytes, ctype: str):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("เปิด http://localhost:8091/ เพื่อสร้างภาพ")
    ThreadingHTTPServer(("127.0.0.1", 8091), Handler).serve_forever()
