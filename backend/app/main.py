import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from . import emergency as emg
from . import llm, replies, services
from .config import norm_lang, settings
from .db import SessionLocal
from .intent import parse_intent
from .models import Contact, Emergency, Medicine, User
from .safety import detect_emergency
from .schemas import (AckIn, EmergencyStartIn, MedicineIn, OnboardIn, PairIn, ReadingIn, ResolveIn, TakeIn, VoiceIn)
from .seed import seed
from .timeutil import iso, utcnow
from .ws import hub

_watchers: dict[int, asyncio.Task] = {}
_EVENT_TYPE = {"retry": "emergency_update", "unresponsive": "unresponsive", "awake_check": "awake_check"}


# ---------------------------------------------------------------- emergency watcher ------------
async def _watch(em_id: int) -> None:
    """One timer loop per emergency. Calls the pure tick() once a second."""
    try:
        while True:
            await asyncio.sleep(1)
            with SessionLocal() as db:
                em = db.get(Emergency, em_id)
                if em is None or em.status != "active":
                    return
                events = emg.tick(db, em)
                data = emg.em_dict(db, em) if events else None
            for ev in events:
                await hub.broadcast({"type": _EVENT_TYPE[ev], "emergency": data})
    finally:
        _watchers.pop(em_id, None)


def ensure_watcher(em_id: int) -> None:
    task = _watchers.get(em_id)
    if task is None or task.done():
        _watchers[em_id] = asyncio.create_task(_watch(em_id))


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed()
    with SessionLocal() as db:  # resume timers for an emergency that was active before a restart
        for em in db.scalars(select(Emergency).where(Emergency.status == "active")):
            ensure_watcher(em.id)
    yield
    for task in list(_watchers.values()):
        task.cancel()


app = FastAPI(title="Saathi API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"],
                   allow_credentials=False)


def tz_offset(request: Request) -> int:
    try:
        value = int(request.headers.get("x-tz-offset", ""))
        if -720 <= value <= 840:
            return value
    except ValueError:
        pass
    return settings.tz_offset_minutes


def _user(db) -> User:
    user = db.scalars(select(User)).first()
    if user is None:
        seed()
        user = db.scalars(select(User)).first()
    return user


async def _trigger_emergency(source: str, phrase: str | None) -> tuple[dict, bool]:
    with SessionLocal() as db:
        em, created = emg.start_emergency(db, source=source, phrase=phrase)
        data = emg.em_dict(db, em)
    if created:
        ensure_watcher(data["id"])
        await hub.broadcast({"type": "emergency_started", "emergency": data})
    else:
        ensure_watcher(data["id"])  # no-op if already running; never a second alert chain
    return data, created


# ---------------------------------------------------------------- basics -----------------------
@app.get("/health")
async def health():
    return {"status": "ok", "app": "saathi", "time": iso(utcnow()), "live_clients": hub.count}


@app.get("/config")
async def config():
    return {
        "simulated": True,
        "ai_replies": await llm.ollama_available(),
        "whatsapp_number": settings.whatsapp_number or None,
        "default_language": settings.default_language,
        "escalate_seconds": settings.escalate_seconds,
        "awake_seconds": settings.awake_seconds,
    }


@app.get("/me")
async def me():
    with SessionLocal() as db:
        user = _user(db)
        contacts = emg.contacts_by_priority(db)
        return {
            "name": user.name, "language": user.language, "onboarded": user.onboarded,
            "pairing_code": user.pairing_code,  # prototype: no auth, shown so a caregiver can pair
            "contacts": [{"id": c.id, "name": c.name, "phone": c.phone, "priority": c.priority} for c in contacts],
        }


@app.post("/onboarding")
async def onboarding(body: OnboardIn):
    with SessionLocal() as db:
        user = _user(db)
        user.language = norm_lang(body.language)
        user.name = body.name.strip()
        user.onboarded = True
        for old in emg.contacts_by_priority(db):
            db.delete(old)
        for i, c in enumerate(body.contacts, start=1):
            db.add(Contact(name=c.name.strip(), phone="".join(ch for ch in c.phone if ch.isdigit() or ch == "+"), priority=i))
        db.commit()
    return await me()


@app.post("/pair")
async def pair(body: PairIn):
    with SessionLocal() as db:
        ok = body.code.strip() == _user(db).pairing_code
    if not ok:
        raise HTTPException(status_code=403, detail="Wrong family code")
    return {"ok": True, "role": "caregiver"}


# ---------------------------------------------------------------- medicines --------------------
@app.get("/medicines")
async def list_medicines(request: Request):
    with SessionLocal() as db:
        return services.medicines_today(db, tz_offset(request))


@app.post("/medicines")
async def create_medicine(body: MedicineIn):
    with SessionLocal() as db:
        med = services.add_medicine(db, body.name.strip(), body.time)
        out = {"id": med.id, "name": med.name, "time": med.time}
    await hub.broadcast({"type": "data_changed", "what": "medicine"})
    return out


@app.post("/medicine/take")
async def medicine_take(body: TakeIn, request: Request):
    off = tz_offset(request)
    with SessionLocal() as db:
        meds = services.mark_taken(db, body.medicine_id, body.by, off)
        state = services.medicines_today(db, off)
    await hub.broadcast({"type": "data_changed", "what": "medicine"})
    return {"taken_ids": [m.id for m in meds], "medicines": state}


# ---------------------------------------------------------------- readings ---------------------
@app.post("/readings")
async def create_reading(body: ReadingIn):
    with SessionLocal() as db:
        row = services.add_reading(db, body.type, body.value, body.value2, body.logged_by)
        out = services.reading_dict(row)
    await hub.broadcast({"type": "data_changed", "what": "reading"})
    return out


@app.get("/readings")
async def get_readings(days: int = Query(7, ge=1, le=90)):
    with SessionLocal() as db:
        return services.readings_since(db, days)


@app.post("/demo/sample-readings")
async def demo_sample_readings():
    with SessionLocal() as db:
        n = services.sample_week(db)
    await hub.broadcast({"type": "data_changed", "what": "reading"})
    return {"added": n, "demo": True}


# ---------------------------------------------------------------- voice ------------------------
@app.post("/voice/intent")
async def voice_intent(body: VoiceIn, request: Request):
    lang = norm_lang(body.language)
    off = tz_offset(request)

    # 1) SAFETY FIRST: deterministic emergency check, before parsing and before any AI text.
    hit = detect_emergency(body.text)
    if hit:
        data, created = await _trigger_emergency("voice", body.text)
        text = replies.say("emergency", lang)
        return {"intent": "emergency", "caption": text, "speak": text, "card": None,
                "emergency": data, "emergency_created": created, "ai_used": False}

    # 2) Rule-based intent parsing.
    intent = parse_intent(body.text)
    card = None
    note = None
    key, kw = "unclear", {}

    with SessionLocal() as db:
        if intent.name == "take_medicine":
            meds = services.mark_taken(db, None, "voice", off)
            if meds:
                key, kw = "took", {"names": services.medicine_labels(meds, lang)}
                card = {"type": "medicine", "ids": [m.id for m in meds], "names": [m.name for m in meds]}
            else:
                key = "took_none"
        elif intent.name == "not_taken":
            key = "not_taken"
        elif intent.name == "log_bp":
            a, b = intent.data["systolic"], intent.data["diastolic"]
            services.add_reading(db, "bp", a, b, "voice")
            key, kw = "bp", {"a": a, "b": b}
            card = {"type": "bp", "systolic": a, "diastolic": b}
            note = replies.range_note("bp", a, b, lang)
        elif intent.name == "log_sugar":
            v = intent.data["value"]
            services.add_reading(db, "sugar", v, None, "voice")
            key, kw = "sugar", {"v": v}
            card = {"type": "sugar", "value": v}
            note = replies.range_note("sugar", v, None, lang)
        elif intent.name == "set_reminder":
            hhmm = intent.data["time"]
            services.add_medicine(db, "@reminder", hhmm)
            key, kw = "reminder", {"time": replies.fmt_time(hhmm, lang)}
            card = {"type": "reminder", "time": hhmm}
        elif intent.name == "list_medicines":
            state = services.medicines_today(db, off)
            if state:
                items = ", ".join(
                    f"{replies.label(s['name'], lang)} {replies.fmt_time(s['time'], lang)} "
                    f"({replies.TAKEN_WORD[lang] if s['status'] == 'taken' else replies.PENDING_WORD[lang]})"
                    for s in state)
                key, kw = "list", {"items": items}
            else:
                key = "list_empty"
            card = {"type": "list", "medicines": state}
        elif intent.name in ("bp_unclear", "sugar_unclear", "reminder_unclear"):
            key = intent.name
        else:
            key = "unclear"

    caption = replies.say(key, lang, **kw)
    if note:
        caption += " " + note
    speak, ai_used = caption, False
    if key in ("took", "bp", "sugar", "reminder") and not note:  # LLM may only reword plain confirmations
        friendly = await llm.friendly_reply(caption, lang)
        if friendly:
            speak, ai_used = friendly, True
    if intent.name in ("take_medicine", "log_bp", "log_sugar", "set_reminder"):
        await hub.broadcast({"type": "data_changed", "what": intent.name})
    return {"intent": intent.name, "caption": caption, "speak": speak, "card": card,
            "emergency": None, "emergency_created": False, "ai_used": ai_used}


# ---------------------------------------------------------------- emergency --------------------
@app.get("/emergency/current")
async def emergency_current():
    with SessionLocal() as db:
        return {"emergency": emg.em_dict(db, emg.get_active(db))}


@app.post("/emergency/start")
async def emergency_start(body: EmergencyStartIn):
    data, created = await _trigger_emergency(body.source, body.phrase)
    return {"created": created, "duplicate": not created, "emergency": data}


@app.post("/emergency/ack")
async def emergency_ack(body: AckIn):
    with SessionLocal() as db:
        em = emg.get_emergency(db, body.emergency_id)
        if em is None or em.status != "active":
            return {"ok": False, "emergency": None}
        if body.by == "caregiver":
            emg.caregiver_ack(db, em)
        else:
            emg.patient_ack(db, em)
        data = emg.em_dict(db, em)
    await hub.broadcast({"type": "emergency_update", "emergency": data, "ack_by": body.by})
    return {"ok": True, "emergency": data}


@app.post("/emergency/resolve")
async def emergency_resolve(body: ResolveIn):
    with SessionLocal() as db:
        em = emg.get_emergency(db, body.emergency_id)
        if em is None or em.status != "active":
            return {"ok": False, "emergency": None}
        emg.resolve(db, em, body.by)
        data = emg.em_dict(db, em)
    await hub.broadcast({"type": "emergency_resolved", "emergency": data})
    return {"ok": True, "emergency": data}


# ---------------------------------------------------------------- caregiver --------------------
@app.get("/caregiver/summary")
async def caregiver_summary(request: Request):
    off = tz_offset(request)
    with SessionLocal() as db:
        user = _user(db)
        active = emg.get_active(db)
        last = db.scalars(select(Emergency).where(Emergency.status == "resolved").order_by(Emergency.id.desc())).first()
        recent_resolved = last if last and last.resolved_at and (utcnow() - last.resolved_at).total_seconds() < 1800 else None
        meds = services.medicines_today(db, off)
        return {
            "patient": {"name": user.name, "language": user.language},
            "medicines": meds,
            "taken_count": sum(1 for m in meds if m["status"] == "taken"),
            "latest_bp": services.latest_reading(db, "bp"),
            "latest_sugar": services.latest_reading(db, "sugar"),
            "readings": services.readings_since(db, 7),
            "emergency": emg.em_dict(db, active),
            "last_resolved": emg.em_dict(db, recent_resolved),
            "server_time": iso(utcnow()),
        }


@app.websocket("/caregiver/live")
async def caregiver_live(ws: WebSocket, role: str = "caregiver"):
    await hub.connect(ws, role)
    try:
        with SessionLocal() as db:
            current = emg.em_dict(db, emg.get_active(db))
        await ws.send_json({"type": "hello", "emergency": current})
        while True:
            await ws.receive_text()  # clients send "ping" to keep the socket alive
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(ws)
