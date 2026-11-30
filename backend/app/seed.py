import secrets

from sqlalchemy import select

from .config import settings
from .db import SessionLocal, init_db
from .models import Medicine, User


def seed() -> None:
    """Create tables and first-run data. Safe to call on every start."""
    init_db()
    with SessionLocal() as db:
        if db.scalars(select(User)).first():
            return
        code = settings.pairing_code or f"{secrets.randbelow(9000) + 1000}"
        db.add(User(role="patient", language=settings.default_language, name="", pairing_code=code, onboarded=False))
        for name, hhmm in (("@morning", "08:00"), ("@afternoon", "14:00"), ("@night", "20:00")):
            db.add(Medicine(name=name, time=hhmm))
        db.commit()
