"""สร้างเสียงอ่านข้อมูลยาทุกตัว (ไฟล์ MP3) ด้วยเสียงไทยแบบ neural แล้วเก็บไว้ใน data/audio

    python -m scripts.make_audio              # สร้างเฉพาะตัวที่ข้อความเปลี่ยน
    python -m scripts.make_audio --all        # สร้างใหม่ทั้งหมด
    python -m scripts.make_audio --show paracetamol   # ดูข้อความที่จะอ่าน (ไม่สร้างเสียง)

ใช้ edge-tts (เสียงผู้ชาย th-TH-NiwatNeural: เสียงทุ้มฟังชัดกว่าสำหรับผู้สูงอายุที่ได้ยินเสียงสูงลดลง) ต้องต่ออินเทอร์เน็ตตอนสร้างเท่านั้น
ไฟล์ที่ได้เป็นไฟล์ธรรมดา เว็บและบอทเปิดได้โดยไม่ต้องเรียกบริการภายนอก
หมายเหตุ: edge-tts เรียกบริการอ่านออกเสียงของ Microsoft Edge ซึ่งไม่ใช่ API ทางการ
ถ้าจะใช้เชิงพาณิชย์ ให้เปลี่ยนไปใช้ Azure Speech หรือ Google Cloud TTS (เสียงเดียวกันได้)
"""
from __future__ import annotations

import os
import argparse
import asyncio
import hashlib
import json
import re

from app.config import ROOT
from app.drugs.repository import DrugRepository

VOICE = os.environ.get("VISMEDS_VOICE", "th-TH-NiwatNeural")
RATE = "-12%"          # ช้าลงเล็กน้อยสำหรับผู้สูงอายุ
BITRATE = 48_000       # edge-tts ส่ง mp3 24kHz 48kbps -> คำนวณความยาวจากขนาดไฟล์
AUDIO = ROOT / "data" / "audio"

# คำย่อที่เสียงสังเคราะห์มักอ่านผิด
WORDS = {
    "มก.": "มิลลิกรัม", "มล.": "มิลลิลิตร", "กก.": "กิโลกรัม", "ซม.": "เซนติเมตร", "ชม.": "ชั่วโมง",
    "NSAIDs": "เอ็นเสด", "NSAID": "เอ็นเสด", "ORS": "โอ อาร์ เอส", "LDL": "แอล ดี แอล",
    "ACE inhibitor": "เอซีอี อินฮิบิเตอร์", "CPM": "ซี พี เอ็ม", "Naphcon-A": "แนฟคอน เอ",
    "%": " เปอร์เซ็นต์",
}
DIGITS = "ศูนย์ หนึ่ง สอง สาม สี่ ห้า หก เจ็ด แปด เก้า".split()


def speakable(text: str) -> str:
    """ทำข้อความให้เสียงอ่านถูก: ขยายคำย่อ อ่านช่วงตัวเลข ตัดวงเล็บภาษาอังกฤษ"""
    t = text
    t = re.sub(r"\(([^)]*[A-Za-z][^)]*)\)", "", t)            # (Paracetamol) -> ตัดทิ้ง
    t = t.replace("(", " ").replace(")", " ")
    for k, v in WORDS.items():
        t = t.replace(k, v)
    t = re.sub(r"\b1669\b", " ".join(DIGITS[int(c)] for c in "1669"), t)   # เบอร์โทร อ่านทีละตัว
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)                   # 4,000 -> 4000
    t = re.sub(r"(\d+)\s*-\s*(\d+)", r"\1 ถึง \2", t)         # 4-6 -> 4 ถึง 6
    t = t.replace("/", " หรือ ")
    t = re.sub(r"[•\-–]\s*", "", t)
    return re.sub(r"\s+", " ", t).strip()


def script_for(drug) -> str:
    """บทอ่าน: ชื่อ -> คืออะไร -> วิธีใช้ -> ข้อควรระวัง -> เมื่อไรต้องไปหาหมอ
    แต่ละประโยคขึ้นบรรทัดใหม่ เสียงจะหยุดเว้นจังหวะให้เอง"""
    lines = [f"{drug.name_th}", drug.about or drug.what_is, "วิธีใช้", *drug.usage, "ข้อควรระวัง", *drug.warnings]
    if drug.see_doctor:
        lines += ["ไปพบแพทย์ทันที ถ้ามีอาการเหล่านี้", *drug.see_doctor]
    return "\n".join(speakable(x) for x in lines if x)


async def _line(text: str) -> bytes:
    import edge_tts
    buf = bytearray()
    async for chunk in edge_tts.Communicate(text, VOICE, rate=RATE).stream():
        if chunk["type"] == "audio":
            buf += chunk["data"]
    return bytes(buf)


async def _synth(text: str, out) -> None:
    """อ่านทีละบรรทัดแล้วต่อกัน — แต่ละบรรทัดจบประโยคเอง จึงมีจังหวะหยุดชัดเจน
    (ไฟล์ mp3 ที่เข้ารหัสแบบเดียวกันต่อกันตรง ๆ ได้)"""
    parts = []
    for line in text.split("\n"):        # ทีละบรรทัด — ส่งพร้อมกันหลายอันแล้วบริการตัดการเชื่อมต่อ
        for attempt in range(6):
            try:
                parts.append(await _line(line))
                break
            except Exception:
                if attempt == 5:
                    raise
                await asyncio.sleep(3 * (attempt + 1))
        await asyncio.sleep(0.6)            # เว้นจังหวะ ไม่ให้บริการตัดการเชื่อมต่อ
    out.write_bytes(b"".join(parts))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--show")
    args = ap.parse_args()
    repo = DrugRepository(ROOT / "data" / "drugs.json")
    if args.show:
        print(script_for(repo.get(args.show)))
        return
    AUDIO.mkdir(parents=True, exist_ok=True)
    meta_f = AUDIO / "durations.json"
    hash_f = AUDIO / "scripts.sha1.json"
    durations = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    hashes = json.loads(hash_f.read_text(encoding="utf-8")) if hash_f.exists() else {}
    for d in repo.all():
        text = script_for(d)
        h = hashlib.sha1(f"{VOICE}{RATE}{text}".encode()).hexdigest()
        out = AUDIO / f"{d.id}.mp3"
        if not args.all and out.exists() and hashes.get(d.id) == h:
            continue
        tmp = out.with_suffix(".part")
        try:
            asyncio.run(_synth(text, tmp))
        except Exception as e:             # ข้ามไปก่อน รันซ้ำทีหลังจะทำต่อเฉพาะตัวที่ยังไม่มี
            print(f"{d.id}: ไม่สำเร็จ ({type(e).__name__})", flush=True)
            tmp.unlink(missing_ok=True)
            continue
        tmp.replace(out)
        durations[out.name] = int(out.stat().st_size * 8 * 1000 / BITRATE)
        hashes[d.id] = h
        print(f"{d.id}: {durations[out.name] / 1000:.0f} วินาที", flush=True)
        # บันทึกทุกตัว — หยุดกลางทางก็ไม่เสียของที่ทำแล้ว
        meta_f.write_text(json.dumps(durations, indent=1, sort_keys=True), encoding="utf-8")
        hash_f.write_text(json.dumps(hashes, indent=1, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
