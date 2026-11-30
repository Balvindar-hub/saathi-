"""State machine tests with a fake clock (no sleeping)."""
from datetime import timedelta

from sqlalchemy import func, select

from app import emergency as emg
from app.models import AlertLog, Contact, Emergency
from app.timeutil import utcnow


def _contacts(db, n=2):
    for i in range(n):
        db.add(Contact(name=f"Contact {i + 1}", phone=f"90000000{i}", priority=i + 1))
    db.commit()


def _alert_count(db, em_id):
    return db.scalar(select(func.count()).select_from(AlertLog).where(AlertLog.emergency_id == em_id))


def test_second_trigger_creates_no_duplicate(db):
    _contacts(db)
    first, created1 = emg.start_emergency(db, "voice", "seene mein dard")
    second, created2 = emg.start_emergency(db, "button")
    assert created1 is True and created2 is False
    assert first.id == second.id
    assert db.scalar(select(func.count()).select_from(Emergency)) == 1
    assert _alert_count(db, first.id) == 1  # one alert, no second chain
    assert second.trigger_count == 2


def test_first_alert_goes_to_priority_one_and_is_simulated(db):
    _contacts(db)
    em, _ = emg.start_emergency(db)
    alert = db.scalars(select(AlertLog)).one()
    assert alert.contact == "Contact 1"
    assert alert.simulated is True and alert.delivery == "not_verified"
    assert "SIMULATED" in alert.message


def test_retries_go_to_next_contact_every_30_seconds(db):
    _contacts(db, 2)
    t0 = utcnow()
    em, _ = emg.start_emergency(db, now=t0)
    assert emg.tick(db, em, t0 + timedelta(seconds=29)) == []
    assert emg.tick(db, em, t0 + timedelta(seconds=30)) == ["retry"]
    names = [a.contact for a in db.scalars(select(AlertLog).order_by(AlertLog.id))]
    assert names == ["Contact 1", "Contact 2"]
    emg.tick(db, em, t0 + timedelta(seconds=45))  # not due yet
    assert _alert_count(db, em.id) == 2


def test_caregiver_ack_stops_retries(db):
    _contacts(db)
    t0 = utcnow()
    em, _ = emg.start_emergency(db, now=t0)
    emg.caregiver_ack(db, em)
    assert "retry" not in emg.tick(db, em, t0 + timedelta(seconds=35))
    assert _alert_count(db, em.id) == 1


def test_unresponsive_alert_after_60_seconds_only_once(db):
    _contacts(db, 2)
    t0 = utcnow()
    em, _ = emg.start_emergency(db, now=t0)
    emg.caregiver_ack(db, em)  # isolate the unresponsive behaviour from retries
    assert emg.tick(db, em, t0 + timedelta(seconds=59)) == []
    events = emg.tick(db, em, t0 + timedelta(seconds=60))
    assert events == ["unresponsive", "awake_check"]
    kinds = [a.kind for a in db.scalars(select(AlertLog).order_by(AlertLog.id))]
    assert kinds.count("unresponsive") == 2  # one per contact
    # 60 s later: another "Are you awake?" prompt but NO second unresponsive alert chain
    assert emg.tick(db, em, t0 + timedelta(seconds=120)) == ["awake_check"]
    kinds = [a.kind for a in db.scalars(select(AlertLog).order_by(AlertLog.id))]
    assert kinds.count("unresponsive") == 2


def test_patient_ack_clears_unresponsive_state(db):
    _contacts(db)
    t0 = utcnow()
    em, _ = emg.start_emergency(db, now=t0)
    emg.tick(db, em, t0 + timedelta(seconds=61))
    assert em.unresponsive is True and em.awake_pending is True
    emg.patient_ack(db, em, t0 + timedelta(seconds=62))
    assert em.unresponsive is False and em.awake_pending is False


def test_resolved_emergency_allows_a_new_one(db):
    first, _ = emg.start_emergency(db)
    emg.resolve(db, first, "caregiver")
    second, created = emg.start_emergency(db)
    assert created is True and second.id != first.id
    assert emg.get_active(db).id == second.id


def test_emergency_without_contacts_still_works_and_is_honest(db):
    em, created = emg.start_emergency(db)
    assert created is True
    alert = db.scalars(select(AlertLog)).one()
    assert alert.contact == "(no family contact saved)" and alert.simulated is True
