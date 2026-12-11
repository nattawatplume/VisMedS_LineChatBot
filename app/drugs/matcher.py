"""จับคู่ข้อความ (ที่ผู้ใช้พิมพ์ หรือที่ OCR อ่านได้จากฉลาก) กับยาในฐานข้อมูล

- ชื่อภาษาอังกฤษ: เทียบเป็นคำ ๆ (กัน "asa" ไปโดนกลางคำอื่น) และทนคำสะกดผิดของ OCR เล็กน้อย
- ชื่อภาษาไทย: ภาษาไทยไม่เว้นวรรค จึงเทียบแบบหาคำย่อยในข้อความที่ตัดช่องว่างออกแล้ว
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

from app.drugs.repository import Drug, DrugRepository

_LATIN = re.compile(r"[a-z0-9]")
_NON_WORD = re.compile(r"[^a-z0-9฀-๿]+")
_ZERO_WIDTH = re.compile(r"[​-‍﻿]")
FUZZY_MIN_LEN = 6        # คำอังกฤษสั้นกว่านี้ต้องตรงเป๊ะ
FUZZY_RATIO = 0.84
MIN_THAI_LEN = 3


@dataclass
class Match:
    drug: Drug
    score: float
    alias: str


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").lower()
    text = _ZERO_WIDTH.sub("", text)
    return _NON_WORD.sub(" ", text).strip()


class DrugMatcher:
    def __init__(self, repo: DrugRepository):
        self._repo = repo
        self._latin: list[tuple[Drug, str]] = []   # (drug, alias ที่ normalize แล้ว)
        self._thai: list[tuple[Drug, str]] = []
        for d in repo.all():
            names = {d.name_th, d.name_en, d.id.replace("-", " "), *d.aliases, *d.model_labels}
            for raw in names:
                a = normalize(raw)
                if not a:
                    continue
                if _LATIN.search(a):
                    self._latin.append((d, a))
                else:
                    a = a.replace(" ", "")
                    if len(a) >= MIN_THAI_LEN:
                        self._thai.append((d, a))

    def find(self, text: str, limit: int = 3) -> list[Match]:
        """คืนยาที่น่าจะใช่ เรียงจากคะแนนมากไปน้อย (คะแนน ~ ความยาวชื่อที่ตรง)"""
        norm = normalize(text)
        if not norm:
            return []
        padded = f" {norm} "
        tokens = set(norm.split())
        compact = norm.replace(" ", "")
        best: dict[str, Match] = {}

        def add(drug: Drug, score: float, alias: str) -> None:
            cur = best.get(drug.id)
            if cur is None or score > cur.score:
                best[drug.id] = Match(drug, score, alias)

        for drug, alias in self._latin:
            if f" {alias} " in padded:
                add(drug, float(len(alias)), alias)
            elif " " not in alias and len(alias) >= FUZZY_MIN_LEN:
                for tok in tokens:
                    if abs(len(tok) - len(alias)) <= 2 and \
                            SequenceMatcher(None, tok, alias).ratio() >= FUZZY_RATIO:
                        add(drug, len(alias) * 0.8, alias)   # สะกดเพี้ยน ให้คะแนนน้อยกว่าตรงเป๊ะ
                        break
        for drug, alias in self._thai:
            if alias in compact:
                add(drug, float(len(alias)), alias)

        return sorted(best.values(), key=lambda m: m.score, reverse=True)[:limit]

    def best(self, text: str) -> Match | None:
        found = self.find(text, limit=1)
        return found[0] if found else None
