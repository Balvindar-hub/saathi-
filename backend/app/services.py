"""Database operations for medicines and readings (no web framework imports)."""
from datetime import timedelta

from sqlalchemy import select

from .models import Medicine, MedicineLog, Reading
from .replies import label
from .timeutil import hhmm_to_minutes, iso, local, utcnow


def _day(now, offset: int) -> str:
    return local(now, offset).date().isoformat()


def medicines_today(db, offset: int, now=None) -> list[dict]:
    now = now or utcnow()
    day = _day(now, offset)
    meds = db.scalars(select(Medicine).where(Medicine.active.is_(True)).order_by(Medicine.time, Medicine.id)).all()
    logs = db.scalars(select(MedicineLog).where(MedicineLog.day == day).order_by(MedicineLog.id)).all()
    taken = {}
    for log in logs:
        taken.setdefault(log.medicine_id, log)
    return [
        {
            "id": m.id,
            "name": m.name,
            "time": m.time,
            "status": "taken" if m.id in taken else "pending",
            "taken_at": iso(taken[m.id].taken_at) if m.id in taken else None,
            "taken_by": taken[m.id].by if m.id in taken else None,
        }
        for m in meds
    ]


def mark_taken(db, medicine_id: int | None, by: str, offset: int, now=None) -> list[Medicine]:
    """Mark ONE medicine as taken today. With no id: the latest pending medicine that is due (or due within
    the next hour); if none is due yet, the next upcoming one. Older pending doses stay 'pending' so
    missed doses are never silently turned into taken ones."""
    now = now or utcnow()
    day = _day(now, offset)
    state = medicines_today(db, offset, now)
    pending = [s for s in state if s["status"] == "pending"]
    if medicine_id is not None:
        chosen = [s for s in pending if s["id"] == medicine_id]
    elif pending:
        cur = hhmm_to_minutes(local(now, offset).strftime("%H:%M"))
        due = [s for s in pending if hhmm_to_minutes(s["time"]) <= cur + 60]
        chosen = [max(due, key=lambda s: hhmm_to_minutes(s["time"]))] if due else [pending[0]]
    else:
        chosen = []
    meds = []
    for s in chosen:
        med = db.get(Medicine, s["id"])
        db.add(MedicineLog(medicine_id=med.id, day=day, taken_at=now, by=by))
        meds.append(med)
    db.commit()
    return meds


def add_medicine(db, name: str, hhmm: str) -> Medicine:
    existing = db.scalars(select(Medicine).where(Medicine.name == name, Medicine.time == hhmm, Medicine.active.is_(True))).first()
    if existing:
        return existing
    med = Medicine(name=name, time=hhmm)
    db.add(med)
    db.commit()
    return med


def medicine_labels(meds: list[Medicine], lang: str) -> str:
    return ", ".join(label(m.name, lang) for m in meds)


def add_reading(db, kind: str, value: float, value2: float | None, by: str, now=None) -> Reading:
    row = Reading(type=kind, value=value, value2=value2, timestamp=now or utcnow(), logged_by=by)
    db.add(row)
    db.commit()
    return row


def reading_dict(r: Reading) -> dict:
    return {"id": r.id, "type": r.type, "value": r.value, "value2": r.value2,
            "timestamp": iso(r.timestamp), "logged_by": r.logged_by}


def readings_since(db, days: int, now=None) -> list[dict]:
    now = now or utcnow()
    since = now - timedelta(days=max(1, min(days, 90)))
    rows = db.scalars(select(Reading).where(Reading.timestamp >= since).order_by(Reading.timestamp, Reading.id)).all()
    return [reading_dict(r) for r in rows]


def latest_reading(db, kind: str) -> dict | None:
    row = db.scalars(select(Reading).where(Reading.type == kind).order_by(Reading.timestamp.desc(), Reading.id.desc())).first()
    return reading_dict(row) if row else None


def sample_week(db, now=None) -> int:
    """DEMO ONLY: fabricate a week of readings so the chart can be shown. Marked logged_by='demo'."""
    now = now or utcnow()
    bp = [(142, 90), (150, 95), (138, 88), (146, 92), (154, 97), (144, 90), (148, 94)]
    sugar = [128, 142, 135, 150, 139, 146, 140]
    for i in range(7):
        t = now - timedelta(days=6 - i, hours=1)
        db.add(Reading(type="bp", value=bp[i][0], value2=bp[i][1], timestamp=t, logged_by="demo"))
        db.add(Reading(type="sugar", value=sugar[i], value2=None, timestamp=t, logged_by="demo"))
    db.commit()
    return 14
