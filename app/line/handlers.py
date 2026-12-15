"""ตรรกะของบอท: รับ event จาก LINE แล้วตอบด้วย Reply API (ไม่นับโควตาข้อความ)

ลำดับเมื่อได้รูป: อ่านตัวหนังสือบนฉลาก (OCR) -> จับคู่ชื่อยากับฐานข้อมูล
-> ถ้าไม่เจอ ใช้โมเดลภาพเดิมเป็นตัวสำรอง -> ถามยืนยันพร้อมรูปยาเสมอ -> แสดงการ์ดยา
"""
from __future__ import annotations

import asyncio
import logging
from urllib.parse import parse_qs

from linebot.v3.messaging import (
    AsyncMessagingApi, AsyncMessagingApiBlob, AudioMessage, CameraAction, CameraRollAction,
    FlexContainer, FlexMessage, MessageAction, PostbackAction, PushMessageRequest, QuickReply,
    QuickReplyItem, ReplyMessageRequest, ShowLoadingAnimationRequest, TextMessage,
)
from linebot.v3.webhooks import (
    FollowEvent, ImageMessageContent, MessageEvent, PostbackEvent, TextMessageContent,
)

from app.drugs.matcher import DrugMatcher
from app.drugs.repository import Drug, DrugRepository
from app.line import flex
from app.llm import guardrails
from app.llm.client import LLMClient
from app.session import SessionStore
from app.vision.classifier import DrugClassifier
from app.vision.label_reader import LabelReader

log = logging.getLogger(__name__)

HELP_WORDS = {"help", "ช่วยเหลือ", "วิธีใช้", "วิธีใช้งาน", "เริ่ม", "เริ่มต้น", "สวัสดี", "hi", "hello"}
LIST_WORDS = {"ยาที่รู้จัก", "รายชื่อยา", "ดูรายชื่อยา", "ยาทั้งหมด", "เลือกตามอาการ", "ค้นตามอาการ", "หมวดยา"}
AUDIO_WORDS = {"ฟังเสียง", "เปิดเสียง", "ขอเสียง", "เล่นเสียง", "ฟังเสียงยา", "ขอฟังวิธีใช้"}
SUGGESTED_QUESTIONS = ["กินตอนไหนดี", "กินกับยาอื่นได้ไหม", "ลืมกินต้องทำยังไง", "มีผลข้างเคียงอะไรบ้าง"]
SHORT_QUERY = 30          # ข้อความสั้นกว่านี้ที่มีชื่อยา = ผู้ใช้ "ถามหายา" -> ส่งการ์ดเลย
CANDIDATE_RATIO = 0.6     # ยาอันดับรองที่คะแนนถึง 60% ของอันดับ 1 ให้เลือกด้วย


def _qr_item(action) -> QuickReplyItem:
    return QuickReplyItem(action=action)


def main_quick_reply() -> QuickReply:
    return QuickReply(items=[
        _qr_item(CameraAction(label="ถ่ายรูปยา")),
        _qr_item(CameraRollAction(label="เลือกรูป")),
        _qr_item(PostbackAction(label="เลือกตามอาการ", data=flex.pb(a="list"), display_text="เลือกตามอาการ")),
        _qr_item(MessageAction(label="วิธีใช้งาน", text="วิธีใช้งาน")),
    ])


def drug_quick_reply(drug: Drug) -> QuickReply:
    items = []
    if DrugRepository.audio_file(drug):
        items.append(_qr_item(PostbackAction(label="ฟังวิธีใช้", data=flex.pb(a="audio", d=drug.id),
                                             display_text="ขอฟังวิธีใช้")))
    items += [_qr_item(MessageAction(label=q, text=q)) for q in SUGGESTED_QUESTIONS[:3]]
    items += [_qr_item(CameraAction(label="ดูยาตัวอื่น"))]
    return QuickReply(items=items)


def flex_message(alt: str, contents: dict) -> FlexMessage:
    return FlexMessage(alt_text=alt[:400], contents=FlexContainer.from_dict(contents))


class BotHandlers:
    def __init__(self, api: AsyncMessagingApi, blob: AsyncMessagingApiBlob,
                 classifier: DrugClassifier | None, drugs: DrugRepository,
                 llm: LLMClient, sessions: SessionStore,
                 base_url: str = "https://vismeds-bot.onrender.com",
                 label_reader: LabelReader | None = None):
        self.api, self.blob = api, blob
        self.classifier, self.drugs = classifier, drugs
        self.matcher = DrugMatcher(drugs)
        self.reader = label_reader
        self.llm, self.sessions = llm, sessions
        self.base_url = base_url

    # ---------- utilities ----------
    async def _reply(self, target, *items, quick_reply: QuickReply | None = None,
                     user_id: str | None = None):
        msgs = [TextMessage(text=i[:5000]) if isinstance(i, str) else i for i in items][:5]
        if quick_reply is not None and msgs:
            msgs[-1].quick_reply = quick_reply

        token, uid = None, user_id
        if isinstance(target, str):
            token = target
        elif target is not None:
            token = getattr(target, "reply_token", None)
            if not uid and getattr(target, "source", None) is not None:
                uid = getattr(target.source, "user_id", None)

        if token:
            try:
                await self.api.reply_message(ReplyMessageRequest(reply_token=token, messages=msgs))
                return
            except Exception:  # noqa: BLE001
                log.warning("reply_message failed, trying push fallback", exc_info=True)
        if uid:
            try:
                await self.api.push_message(PushMessageRequest(to=uid, messages=msgs))
            except Exception:  # noqa: BLE001
                log.exception("push_message fallback failed")
        else:
            log.error("Cannot reply or push: no valid reply_token or user_id")

    async def _loading(self, user_id: str | None, seconds: int = 10):
        if not user_id:
            return
        try:  # ใช้ได้เฉพาะแชต 1:1 — พลาดก็ไม่เป็นไร
            await self.api.show_loading_animation(
                ShowLoadingAnimationRequest(chat_id=user_id, loading_seconds=seconds))
        except Exception:  # noqa: BLE001
            log.debug("loading animation failed", exc_info=True)

    def _drug_messages(self, drug: Drug) -> list:
        return [flex_message(f"{drug.name_th}: {drug.what_is} (ปัดดูวิธีใช้และข้อควรระวัง)",
                             flex.drug_card(self.drugs, drug, self.base_url))]

    async def _send_drug(self, event, drug: Drug, user_id: str | None):
        self.sessions.get(user_id or "anon").current_drug_id = drug.id
        await self._reply(event, *self._drug_messages(drug),
                          quick_reply=drug_quick_reply(drug), user_id=user_id)

    async def _send_audio(self, event, drug: Drug | None, user_id: str | None):
        if drug and (info := self.drugs.get_audio_info(drug, self.base_url)):
            url, ms = info
            await self._reply(event, f"เสียงอ่านวิธีใช้ {drug.name_th}",
                              AudioMessage(original_content_url=url, duration=ms),
                              quick_reply=drug_quick_reply(drug), user_id=user_id)
        elif drug:
            await self._reply(event, f"ยา {drug.name_th} ยังไม่มีไฟล์เสียงค่ะ "
                                     "กด \"ดูข้อมูลเต็ม\" บนการ์ดเพื่อขยายตัวหนังสือได้นะคะ",
                              user_id=user_id)
        else:
            await self._reply(event, "ยังไม่ได้เลือกยาค่ะ ส่งรูปยาหรือพิมพ์ชื่อยาก่อนนะคะ",
                              quick_reply=main_quick_reply(), user_id=user_id)

    async def _send_candidates(self, event, drugs: list[Drug], user_id: str | None):
        self.sessions.get(user_id or "anon").pending_drug_id = drugs[0].id
        alt = "ใช่ยานี้ไหม: " + ", ".join(d.name_th for d in drugs)
        await self._reply(event, flex_message(alt, flex.confirm_carousel(self.drugs, drugs, self.base_url)),
                          user_id=user_id)

    def _candidates(self, text: str) -> list[Drug]:
        found = self.matcher.find(text, limit=3)
        if not found:
            return []
        top = found[0].score
        return [m.drug for m in found if m.score >= top * CANDIDATE_RATIO]

    # ---------- dispatch ----------
    async def dispatch(self, event) -> None:
        try:
            if isinstance(event, FollowEvent):
                await self._reply(event, flex_message("ยินดีต้อนรับสู่ VisMedS ส่งรูปยามาได้เลย",
                                                      flex.welcome_card(self.base_url)),
                                  quick_reply=main_quick_reply())
            elif isinstance(event, MessageEvent):
                if isinstance(event.message, TextMessageContent):
                    await self.on_text(event)
                elif isinstance(event.message, ImageMessageContent):
                    await self.on_image(event)
                else:
                    await self._reply(event, "ตอนนี้รับได้เฉพาะข้อความและรูปภาพค่ะ",
                                      quick_reply=main_quick_reply())
            elif isinstance(event, PostbackEvent):
                await self.on_postback(event)
        except Exception:  # noqa: BLE001
            log.exception("handler failed")
            try:
                await self._reply(event, "ขออภัยค่ะ ระบบขัดข้อง ลองใหม่อีกครั้งนะคะ",
                                  quick_reply=main_quick_reply())
            except Exception:  # noqa: BLE001
                log.exception("fallback reply failed")

    # ---------- text ----------
    async def on_text(self, event: MessageEvent) -> None:
        text = event.message.text.strip()
        user_id = event.source.user_id if event.source else None
        sess = self.sessions.get(user_id or "anon")

        if (urgent := guardrails.check_emergency(text)) is not None:
            await self._reply(event, urgent, user_id=user_id)
            return
        low = text.lower()
        if low in HELP_WORDS:
            await self._reply(event, flex_message("วิธีใช้ VisMedS", flex.welcome_card(self.base_url)),
                              quick_reply=main_quick_reply(), user_id=user_id)
            return
        if text in LIST_WORDS:
            await self._reply(event, flex_message("เลือกยาตามอาการ ปัดดูหมวดอื่นได้", flex.catalog_carousel(self.drugs)),
                              user_id=user_id)
            return
        if text in AUDIO_WORDS:
            drug = self.drugs.get(sess.current_drug_id) if sess.current_drug_id else None
            await self._send_audio(event, drug, user_id)
            return

        candidates = self._candidates(text)
        if candidates and len(text) <= SHORT_QUERY:
            if len(candidates) == 1:
                await self._send_drug(event, candidates[0], user_id)
            else:
                await self._send_candidates(event, candidates, user_id)
            return

        await self._loading(user_id, 20)
        focus = [d.id for d in candidates]
        answer = await self.llm.reply(sess.history, text, sess.current_drug_id, focus)
        self.sessions.add_turn(user_id or "anon", text, answer)
        current = self.drugs.get(sess.current_drug_id) if sess.current_drug_id else None
        await self._reply(event, answer,
                          quick_reply=drug_quick_reply(current) if current else main_quick_reply(),
                          user_id=user_id)

    # ---------- image ----------
    async def identify(self, image_bytes: bytes) -> tuple[list[Drug], str]:
        """คืน (ยาที่น่าจะใช่, ข้อความที่ OCR อ่านได้) — แยกออกมาให้ทดสอบได้"""
        read = ""
        if self.reader is not None and self.reader.enabled:
            read = await self.reader.read(image_bytes)
            if found := self._candidates(read):
                log.info("ocr matched %s from %r", [d.id for d in found], read[:120])
                return found, read
        if self.classifier is not None:
            pred = await asyncio.to_thread(self.classifier.predict, image_bytes)
            log.info("predict label=%s conf=%.3f margin=%.3f ok=%s",
                     pred.label, pred.confidence, pred.margin, pred.is_confident)
            if pred.is_confident and (drug := self.drugs.by_label(pred.label)):
                return [drug], read
        return [], read

    async def on_image(self, event: MessageEvent) -> None:
        user_id = event.source.user_id if event.source else None
        await self._loading(user_id, 20)
        raw = await self.blob.get_message_content(event.message.id)
        image_bytes = b"".join([c async for c in raw] if hasattr(raw, "__aiter__") else [raw])
        drugs, read = await self.identify(image_bytes)
        if not drugs:
            await self._reply(event, flex_message("ยังดูไม่ออกว่าเป็นยาอะไร ลองถ่ายใหม่ให้เห็นชื่อยาชัด ๆ",
                                                  flex.not_found_card(self.base_url, read)),
                              quick_reply=main_quick_reply(), user_id=user_id)
            return
        await self._send_candidates(event, drugs, user_id)

    # ---------- postback ----------
    async def on_postback(self, event: PostbackEvent) -> None:
        user_id = event.source.user_id if event.source else None
        data = {k: v[0] for k, v in parse_qs(event.postback.data).items()}
        sess = self.sessions.get(user_id or "anon")
        action = data.get("a")
        drug = self.drugs.get(data.get("d", "")) if data.get("d") else None

        if action in ("yes", "show") and drug:
            sess.pending_drug_id = None
            await self._send_drug(event, drug, user_id)
        elif action == "audio":
            await self._send_audio(event, drug, user_id)
        elif action == "ask" and drug:
            sess.current_drug_id = drug.id
            await self._reply(event, f"พิมพ์คำถามเกี่ยวกับ \"{drug.name_th}\" ได้เลยค่ะ\n"
                                     "หรือกดคำถามที่พบบ่อยด้านล่าง",
                              quick_reply=QuickReply(items=[_qr_item(MessageAction(label=q, text=q))
                                                            for q in SUGGESTED_QUESTIONS]),
                              user_id=user_id)
        elif action == "list":
            await self._reply(event, flex_message("เลือกยาตามอาการ ปัดดูหมวดอื่นได้", flex.catalog_carousel(self.drugs)),
                              user_id=user_id)
        elif action == "no":
            sess.pending_drug_id = None
            await self._reply(event, "ขออภัยค่ะ ลองถ่ายรูปใหม่ให้เห็นชื่อยาชัด ๆ "
                                     "หรือพิมพ์ชื่อยาที่เห็นบนฉลากมาได้เลยค่ะ",
                              quick_reply=main_quick_reply(), user_id=user_id)
        else:
            await self._reply(event, "ลองส่งรูปยาหรือพิมพ์ชื่อยาอีกครั้งนะคะ",
                              quick_reply=main_quick_reply(), user_id=user_id)
