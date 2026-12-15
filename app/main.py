import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from linebot.v3 import WebhookParser
from linebot.v3.messaging import (
    AsyncApiClient, AsyncMessagingApi, AsyncMessagingApiBlob, Configuration,
)

from app.config import get_settings
from app.drugs.repository import DrugRepository
from app.line.handlers import BotHandlers
from app.line.webhook import router
from app.llm.client import LLMClient
from app.session import SessionStore
from app.vision.classifier import DrugClassifier
from app.vision.label_reader import LabelReader


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    logging.basicConfig(level=s.log_level,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    drugs = DrugRepository(s.drugs_path)
    classifier = DrugClassifier(s.model_path, s.labels_path, s.input_norm,
                                s.conf_threshold, s.margin_threshold)
    api_client = AsyncApiClient(Configuration(access_token=s.line_channel_access_token))
    llm = LLMClient(s, drugs)
    reader = LabelReader(s.ocr_api_key or s.llm_api_key, s.ocr_base_url or s.llm_base_url,
                         s.ocr_model, s.llm_timeout_s)
    app.state.parser = WebhookParser(s.line_channel_secret)
    app.state.handlers = BotHandlers(
        api=AsyncMessagingApi(api_client),
        blob=AsyncMessagingApiBlob(api_client),
        classifier=classifier,
        drugs=drugs,
        llm=llm,
        sessions=SessionStore(s.session_ttl_s, s.session_max_turns),
        base_url=s.app_base_url,
        label_reader=reader,
    )
    yield
    await reader.aclose()
    await llm.aclose()
    await api_client.close()


s = get_settings()
app = FastAPI(title="VisMedS", lifespan=lifespan)
app.include_router(router)
app.add_middleware(GZipMiddleware, minimum_size=800)

# ให้บริการไฟล์เสียงสำหรับ LINE Audio Message
audio_path = s.drugs_path.parent / "audio"
if audio_path.exists():
    app.mount("/static/audio", StaticFiles(directory=audio_path), name="audio")

# ---------- เว็บ (อ่านฐานข้อมูลยาชุดเดียวกับบอท) ----------
WEB = s.drugs_path.parent.parent / "web"
web_drugs = DrugRepository(s.drugs_path)
app.mount("/web", StaticFiles(directory=WEB), name="web")


@app.get("/api/drugs")
async def api_drugs():
    return {
        "disclaimer": web_drugs.disclaimer,
        "categories": [c.__dict__ for c in web_drugs.categories],
        "forms": web_drugs.forms,
        # voice = ไฟล์เสียงที่ใช้จริง (เสียงที่สร้างใหม่ก่อน ถ้าไม่มีใช้ไฟล์บันทึกเดิม)
        "drugs": [{**d.to_dict(), "voice": web_drugs.audio_file(d)} for d in web_drugs.all()],
    }


@app.get("/", include_in_schema=False)
async def web_home():
    return FileResponse(WEB / "index.html")


@app.get("/drug/{drug_id}", include_in_schema=False)
async def web_drug(drug_id: str):
    if web_drugs.get(drug_id) is None:
        raise HTTPException(status_code=404, detail="drug not found")
    return FileResponse(WEB / "drug.html")


@app.get("/about", include_in_schema=False)
async def web_about():
    return FileResponse(WEB / "about.html")


@app.get("/my", include_in_schema=False)
async def web_my():
    return FileResponse(WEB / "my.html")


# service worker ต้องอยู่ที่ราก จึงคุมได้ทุกหน้า (ใช้เปิดหน้าเว็บที่เคยเปิดแล้วได้แม้ไม่มีเน็ต)
@app.get("/sw.js", include_in_schema=False)
async def web_sw():
    return FileResponse(WEB / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/manifest.webmanifest", include_in_schema=False)
async def web_manifest():
    return FileResponse(WEB / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

