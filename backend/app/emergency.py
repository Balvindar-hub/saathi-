"""Emergency state machine (SIMULATED delivery).

Rules implemented here, all deterministic and unit-testable with a fake clock:
  * Only ONE active emergency at a time (lock + DB partial unique index). A second trigger bumps
    `trigger_count` on the existing record and creates NO new alert.
  * Alert goes to the priority-1 contact immediately. If the caregiver has not acknowledged, retry
    every ESCALATE_SECONDS (30) to the NEXT contact (wrapping around).
  * If the patient has not responded for AWAKE_SECONDS (60) -> one "unresponsive" alert to all
    contacts, then an "Are you awake?" prompt every 60 s until the patient answers.
  * Nothing here claims delivery: every AlertLog row is simulated=True, delivery="not_verified".
"""
import threading

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .config import settings
from .models import AlertLog, Contact, Emergency, User
from .timeutil import iso, utcnow

_start_lock = threading.Lock()


def get_active(db) -> Emergency | None:
    return db.scalars(select(Emergency).where(Emergency.status == "active").order_by(Emergency.id.desc())).first()


def get_emergency(db, emergency_id: int | None) -> Emergency | None:
    return db.get(Emergency, emergency_id) if emergency_id else get_active(db)


def contacts_by_priority(db) -> list[Contact]:
    return list(db.scalars(select(Contact).order_by(Contact.priority, Contact.id)))


def _patient_name(db) -> str:
    user = db.scalars(select(User)).first()
    return (user.name or "").strip() if user else ""


_REASON = {
    "alert": "needs help",
    "retry": "still needs help (no reply yet)",
    "unresponsive": "is NOT responding to check-ins",
}


def _log_alert(db, em: Emergency, contact: Contact | None, kind: str, now) -> AlertLog:
    who = _patient_name(db) or "The patient"
    row = AlertLog(
        emergency_id=em.id,
        contact=contact.name if contact else "(no family contact saved)",
        phone=contact.phone if contact else "",
        kind=kind,
        message=f"SIMULATED, not actually sent. {who} {_REASON[kind]}.",
        simulated=True,
        delivery="not_verified",
        created_at=now,
    )
    db.add(row)
    return row


def start_emergency(db, source: str = "button", phrase: str | None = None, now=None) -> tuple[Emergency, bool]:
    """Returns (emergency, created). created=False means an emergency was already active (deduped)."""
    now = now or utcnow()
    with _start_lock:
        existing = get_active(db)
        if existing:
            existing.trigger_count = (existing.trigger_count or 1) + 1
            db.commit()
            return existing, False
        em = Emergency(
            status="active", started_at=now, source=source, phrase=(phrase or "")[:200],
            last_alert_at=now, last_patient_response_at=now, alert_index=0, trigger_count=1,
        )
        db.add(em)
        try:
            db.flush()
        except IntegrityError:  # another writer won the race: the DB index enforces one active row
            db.rollback()
            return get_active(db), False
        contacts = contacts_by_priority(db)
        _log_alert(db, em, contacts[0] if contacts else None, "alert", now)
        db.commit()
        return em, True


def tick(db, em: Emergency, now=None) -> list[str]:
    """Advance timers. Returns event names: 'retry', 'unresponsive', 'awake_check'."""
    now = now or utcnow()
    events: list[str] = []
    if em.status != "active":
        return events
    contacts = contacts_by_priority(db)

    if not em.caregiver_acked and (now - em.last_alert_at).total_seconds() >= settings.escalate_seconds:
        if contacts:
            em.alert_index = (em.alert_index + 1) % len(contacts)
            _log_alert(db, em, contacts[em.alert_index], "retry", now)
            events.append("retry")
        em.last_alert_at = now

    ref = max(em.last_patient_response_at, em.last_awake_prompt_at or em.last_patient_response_at)
    if (now - ref).total_seconds() >= settings.awake_seconds:
        if not em.unresponsive:  # one unresponsive chain per silence, never duplicated
            em.unresponsive = True
            for contact in contacts or [None]:
                _log_alert(db, em, contact, "unresponsive", now)
            events.append("unresponsive")
        em.awake_pending = True
        em.last_awake_prompt_at = now
        events.append("awake_check")

    if events:
        db.commit()
    return events


def patient_ack(db, em: Emergency, now=None) -> None:
    """Patient says 'I'm awake': clears unresponsive state and restarts the 60 s clock."""
    em.last_patient_response_at = now or utcnow()
    em.awake_pending = False
    em.unresponsive = False
    em.last_awake_prompt_at = None
    db.commit()


def caregiver_ack(db, em: Emergency) -> None:
    em.caregiver_acked = True  # stops the 30 s contact retries
    db.commit()


def resolve(db, em: Emergency, by: str, now=None) -> None:
    em.status = "resolved"
    em.resolved_at = now or utcnow()
    em.resolved_by = by
    em.awake_pending = False
    db.commit()


def em_dict(db, em: Emergency | None) -> dict | None:
    if em is None:
        return None
    alerts = db.scalars(select(AlertLog).where(AlertLog.emergency_id == em.id).order_by(AlertLog.id)).all()
    return {
        "id": em.id,
        "status": em.status,
        "started_at": iso(em.started_at),
        "resolved_at": iso(em.resolved_at),
        "resolved_by": em.resolved_by,
        "source": em.source,
        "phrase": em.phrase,
        "trigger_count": em.trigger_count,
        "caregiver_acked": em.caregiver_acked,
        "unresponsive": em.unresponsive,
        "awake_pending": em.awake_pending,
        "simulated": True,
        "alerts": [
            {
                "id": a.id, "contact": a.contact, "phone": a.phone, "kind": a.kind, "message": a.message,
                "simulated": a.simulated, "delivery": a.delivery, "created_at": iso(a.created_at),
            }
            for a in alerts
        ],
    }
