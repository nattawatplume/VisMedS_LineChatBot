"""อ่านตัวหนังสือบนฉลาก / ซองยา / แผงยา ด้วยโมเดล OCR ผ่าน API แบบ OpenAI-compatible

ค่าเริ่มต้นใช้ Typhoon OCR (เก่งภาษาไทย) ที่ api.opentyphoon.ai ด้วย key เดียวกับแชต
เปลี่ยนเป็นโมเดลอ่านภาพตัวอื่นได้ (เช่น gemini-2.5-flash) ผ่าน OCR_BASE_URL / OCR_MODEL / OCR_API_KEY

ตัวนี้ "อ่าน" อย่างเดียว ไม่ให้โมเดลเดาว่าเป็นยาอะไร — การจับคู่ชื่อยาทำใน app/drugs/matcher.py
เพื่อให้ตอบได้เฉพาะยาที่มีในฐานข้อมูลเท่านั้น
"""
from __future__ import annotations

import base64
import io
import logging

import httpx
from PIL import Image, ImageOps

log = logging.getLogger(__name__)

PROMPT = (
    "Read and transcribe ALL text visible in this image exactly as printed "
    "(Thai and English), including drug names, strengths and label instructions. "
    "Output plain text only. Do not explain, translate or guess."
)
MAX_SIDE = 1600   # ย่อรูปก่อนส่ง ประหยัดเวลาและโควตา แต่ยังอ่านตัวเล็กได้


def prepare_image(image_bytes: bytes) -> str:
    """แก้การหมุนจาก EXIF, ย่อขนาด, แปลงเป็น data URI (JPEG)"""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


class LabelReader:
    def __init__(self, api_key: str, base_url: str, model: str, timeout_s: float = 25.0,
                 transport: httpx.AsyncBaseTransport | None = None):
        self.model = model
        self._http: httpx.AsyncClient | None = None
        if api_key and model:
            self._http = httpx.AsyncClient(
                base_url=base_url.rstrip("/"),
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=timeout_s, transport=transport)

    @property
    def enabled(self) -> bool:
        return self._http is not None

    async def aclose(self) -> None:
        if self._http is not None:
            await self._http.aclose()

    async def read(self, image_bytes: bytes) -> str:
        """คืนข้อความที่อ่านได้ หรือ "" ถ้าปิดใช้งาน/ล้มเหลว (ห้ามทำให้บอทล่ม)"""
        if self._http is None:
            return ""
        try:
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url", "image_url": {"url": prepare_image(image_bytes)}},
                ]}],
                "max_tokens": 1024,
                "temperature": 0.1,
            }
            r = await self._http.post("/chat/completions", json=payload)
            if r.status_code >= 400:
                log.warning("OCR failed status=%s body=%s", r.status_code, r.text[:300])
                return ""
            return (r.json()["choices"][0]["message"]["content"] or "").strip()
        except Exception:  # noqa: BLE001
            log.exception("OCR call failed")
            return ""
