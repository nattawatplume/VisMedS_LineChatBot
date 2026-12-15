"""ทดสอบส่วนใหม่: จับคู่ชื่อยา, OCR, การ์ด Flex, เว็บ"""
import asyncio
import io
import json
import os

import httpx
import numpy as np
import pytest
from PIL import Image

os.environ.setdefault("LINE_CHANNEL_SECRET", "test-secret")
os.environ.setdefault("LINE_CHANNEL_ACCESS_TOKEN", "test-token")
os.environ["LLM_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402
from linebot.v3.messaging import FlexContainer  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.drugs.matcher import DrugMatcher  # noqa: E402
from app.drugs.repository import DrugRepository  # noqa: E402
from app.line import flex  # noqa: E402
from app.line.handlers import BotHandlers  # noqa: E402
from app.vision.label_reader import LabelReader  # noqa: E402

REPO = DrugRepository(get_settings().drugs_path)
M = DrugMatcher(REPO)
BASE = "https://example.test"


def _img() -> bytes:
    buf = io.BytesIO()
    Image.fromarray(np.random.randint(0, 255, (120, 160, 3), dtype=np.uint8)).save(buf, "JPEG")
    return buf.getvalue()


# ---------- matcher ----------
@pytest.mark.parametrize("text,expected", [
    ("AMLODIPINE 5 mg tablets", "amlodipine"),
    ("Amlodipne 5mg", "amlodipine"),                    # OCR สะกดเพี้ยน
    ("ซาร่า", "paracetamol"),
    ("พาราเซตามอล 500 มก.", "paracetamol"),
    ("Metafin-500 Metformin Hydrochloride", "metformin"),
    ("ยาธาตุน้ำขาวตรากระต่ายบิน", "thatu-nam-khao"),
    ("รพ.ศิริราช นายสมชาย LOSARTAN POTASSIUM 50 MG วันละ 1 ครั้ง", "losartan"),
    ("Atorvastatin 20", "atorvastatin"),
])
def test_matcher_finds(text, expected):
    assert M.best(text).drug.id == expected


@pytest.mark.parametrize("text", ["asahi beer", "สวัสดีครับ", "", "กินข้าวยัง"])
def test_matcher_no_false_positive(text):
    assert M.best(text) is None


def test_combo_label_offers_both():
    ids = [m.drug.id for m in M.find("Paracetamol and Orphenadrine Citrate TORRENT")]
    assert ids[0] == "orphenadrine-para" and "paracetamol" in ids


def test_unique_ids_and_rx_have_no_self_dosing():
    ids = [d.id for d in REPO.all()]
    assert len(ids) == len(set(ids))
    for d in REPO.all():
        if d.rx:
            assert "แพทย์" in d.usage[0], d.id


# ---------- flex ----------
def test_all_flex_cards_parse():
    for d in REPO.all():
        FlexContainer.from_dict(flex.drug_card(REPO, d, BASE))
    FlexContainer.from_dict(flex.confirm_carousel(REPO, REPO.all()[:3], BASE))
    FlexContainer.from_dict(flex.welcome_card(BASE))
    FlexContainer.from_dict(flex.not_found_card(BASE, "x"))
    cat = flex.catalog_carousel(REPO)
    FlexContainer.from_dict(cat)
    assert len(json.dumps(cat).encode()) < 50_000        # ขีดจำกัดขนาดของ LINE


def test_card_links_to_web_and_image():
    card = json.dumps(flex.drug_card(REPO, REPO.get("amlodipine"), BASE), ensure_ascii=False)
    assert f"{BASE}/drug/amlodipine" in card
    assert f"{BASE}/web/renders/amlodipine.jpg" in card or f"{BASE}/web/images/amlodipine.jpg" in card
    assert "ยาตามแพทย์สั่ง" in card


def test_drug_card_is_three_swipeable_parts_within_limits():
    """ภาพรวม > วิธีใช้ > ข้อควรระวัง และทุกยาต้องผ่านสเปก Flex + ขนาดไม่เกินที่ LINE รับ"""
    for d in REPO.all():
        card = flex.drug_card(REPO, d, BASE)
        assert card["type"] == "carousel" and len(card["contents"]) == 3
        FlexContainer.from_dict(card)
        assert len(json.dumps(card).encode()) < 50_000


def test_confirm_card_prefers_real_photo_to_compare():
    bubble = flex.confirm_bubble(REPO, REPO.get("amlodipine"), BASE, "ใช่ยานี้ไหมคะ")
    assert bubble["hero"]["url"] == f"{BASE}/web/images/amlodipine.jpg"


# ---------- OCR + identify ----------
def _reader(handler):
    return LabelReader("k", "https://ocr.test/v1", "typhoon-ocr", transport=httpx.MockTransport(handler))


def _bot(reader, classifier=None):
    from app.llm.client import LLMClient
    from app.session import SessionStore
    s = get_settings()
    return BotHandlers(api=None, blob=None, classifier=classifier, drugs=REPO,
                       llm=LLMClient(s, REPO), sessions=SessionStore(60, 4),
                       base_url=BASE, label_reader=reader)


def test_identify_from_ocr_text():
    seen = {}

    def handler(req):
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "Amlodipine 5 mg\nGPO"}}]})

    drugs, read = asyncio.run(_bot(_reader(handler)).identify(_img()))
    assert [d.id for d in drugs] == ["amlodipine"] and "Amlodipine" in read
    content = seen["body"]["messages"][0]["content"]
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")


def test_identify_ocr_down_falls_back_to_classifier():
    class Clf:
        def predict(self, _):
            from app.vision.classifier import Prediction
            return Prediction("ซาร่า", 0.95, 0.9, [], True)

    drugs, _ = asyncio.run(_bot(_reader(lambda r: httpx.Response(500)), Clf()).identify(_img()))
    assert [d.id for d in drugs] == ["paracetamol"]


def test_identify_nothing():
    h = lambda r: httpx.Response(200, json={"choices": [{"message": {"content": "สวัสดี"}}]})  # noqa: E731
    assert asyncio.run(_bot(_reader(h)).identify(_img()))[0] == []


def test_prompt_focus_keeps_prompt_small():
    from app.llm.client import LLMClient
    llm = LLMClient(get_settings(), REPO)
    small = llm.build_system(None, ["amlodipine"])
    assert "แอมโลดิปีน" in small and "ข้อควรระวัง:" in small
    assert small.count("ข้อควรระวัง:") == 1 and "เมทฟอร์มิน" in small   # ยาอื่นมีแค่ชื่อ


# ---------- เว็บ ----------
def test_web_routes():
    from app.main import app
    with TestClient(app) as c:
        data = c.get("/api/drugs").json()
        assert len(data["drugs"]) == len(REPO.all()) and data["categories"]
        assert c.get("/").status_code == 200
        assert c.get("/drug/paracetamol").status_code == 200
        assert c.get("/drug/nope").status_code == 404
        assert c.get("/about").status_code == 200
        assert c.get("/web/images/paracetamol.jpg").status_code == 200
