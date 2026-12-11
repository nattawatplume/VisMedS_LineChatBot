"""ฐานข้อมูลยา (อ่านจาก data/drugs.json) — แหล่งข้อมูลยาแหล่งเดียวของทั้งบอทและเว็บ"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Category:
    id: str
    name_th: str
    emoji: str = ""


@dataclass(frozen=True)
class Drug:
    id: str
    name_th: str
    generic: str
    what_is: str
    name_en: str = ""
    category: str = "other"
    rx: bool = False                     # ยาตามใบสั่งแพทย์ -> ไม่ให้ขนาดยาเอง
    aliases: tuple[str, ...] = ()        # ชื่อที่อาจพิมพ์บนฉลาก/ที่คนเรียก ใช้จับคู่ OCR และข้อความ
    indications: tuple[str, ...] = ()
    usage: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    image: str | None = None             # ไฟล์ใน web/images
    audio: str | None = None             # ไฟล์ใน data/audio
    model_labels: tuple[str, ...] = ()   # ชื่อคลาสของโมเดลภาพ (TFLite) ที่หมายถึงยานี้
    verified: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "Drug":
        d = dict(d)
        for k in ("aliases", "indications", "usage", "warnings", "model_labels"):
            d[k] = tuple(d.get(k) or ())
        return cls(**d)

    def to_dict(self) -> dict:
        return asdict(self)


AUDIO_DURATIONS_MS: dict[str, int] = {
    "sara.mp3": 18000,
    "thatu-nam-khao.mp3": 20400,
    "tylenol.mp3": 20000,
}


class DrugRepository:
    def __init__(self, path: Path):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        self.disclaimer: str = raw.get("disclaimer", "")
        self.categories: list[Category] = [Category(**c) for c in raw.get("categories", [])]
        self._cat = {c.id: c for c in self.categories}
        self._drugs = {d["id"]: Drug.from_dict(d) for d in raw["drugs"]}
        self._by_label = {lbl: d for d in self._drugs.values() for lbl in d.model_labels}

    def all(self) -> list[Drug]:
        return list(self._drugs.values())

    def get(self, drug_id: str) -> Drug | None:
        return self._drugs.get(drug_id)

    def by_label(self, label: str) -> Drug | None:
        return self._by_label.get(label)

    def category(self, cat_id: str) -> Category | None:
        return self._cat.get(cat_id)

    # ---- URL ----
    def get_audio_info(self, drug: Drug, base_url: str) -> tuple[str, int] | None:
        if not drug.audio:
            return None
        url = f"{base_url.rstrip('/')}/static/audio/{drug.audio}"
        return url, AUDIO_DURATIONS_MS.get(drug.audio, 18000)

    @staticmethod
    def image_url(drug: Drug, base_url: str) -> str:
        name = drug.image or "placeholder.png"
        return f"{base_url.rstrip('/')}/web/images/{name}"

    @staticmethod
    def page_url(drug: Drug, base_url: str) -> str:
        return f"{base_url.rstrip('/')}/drug/{drug.id}"

    # ---- ข้อความธรรมดา (ใช้เป็น alt text / ตัวสำรองเมื่อส่ง Flex ไม่ได้) ----
    @staticmethod
    def _bullets(items) -> str:
        return "\n".join(f"– {i}" for i in items)

    def format_reply(self, drug: Drug) -> str:
        parts = [
            f"💊 {drug.name_th}",
            f"{drug.what_is}\n(ตัวยา: {drug.generic})",
            f"📌 ใช้รักษา\n{self._bullets(drug.indications)}",
            f"💡 วิธีใช้\n{self._bullets(drug.usage)}",
            f"⚠️ ข้อควรระวัง\n{self._bullets(drug.warnings)}",
            self.disclaimer,
        ]
        return "\n\n".join(p for p in parts if p)

    # ---- context สำหรับ LLM ----
    @staticmethod
    def _block(d: Drug) -> str:
        rx = " | ยาตามใบสั่งแพทย์ ห้ามแนะนำขนาดยาเอง" if d.rx else ""
        return (f"[{d.id}] {d.name_th} | ตัวยา: {d.generic} | คือ: {d.what_is}{rx}\n"
                f"ใช้รักษา: {'; '.join(d.indications)}\n"
                f"วิธีใช้: {'; '.join(d.usage)}\n"
                f"ข้อควรระวัง: {'; '.join(d.warnings)}")

    def to_prompt_context(self, focus_ids: list[str] | None = None) -> str:
        """ยาที่เกี่ยวข้อง (focus) ใส่ข้อมูลเต็ม ที่เหลือใส่แค่ชื่อ — prompt ไม่บวมเมื่อยาเยอะขึ้น
        ถ้าไม่ระบุ focus เลย ใส่ข้อมูลเต็มทุกตัว"""
        if focus_ids is None:
            return "\n\n".join(self._block(d) for d in self._drugs.values())
        focus = [self._drugs[i] for i in dict.fromkeys(focus_ids) if i in self._drugs]
        others = [d for d in self._drugs.values() if d not in focus]
        parts = [self._block(d) for d in focus]
        if others:
            parts.append("ยาอื่นที่มีในฐานข้อมูล (ถ้าผู้ใช้ถามถึง ให้ชวนพิมพ์ชื่อยานั้นเพื่อดูข้อมูลเต็ม): "
                         + ", ".join(d.name_th for d in others))
        return "\n\n".join(parts)
