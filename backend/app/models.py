from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base
from .timeutil import utcnow


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[str] = mapped_column(String(16), default="patient")
    language: Mapped[str] = mapped_column(String(8), default="hi")
    name: Mapped[str] = mapped_column(String(80), default="")
    pairing_code: Mapped[str] = mapped_column(String(8), default="0000")
    onboarded: Mapped[bool] = mapped_column(Boolean, default=False)


class Contact(Base):
    __tablename__ = "contacts"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(24), default="")
    priority: Mapped[int] = mapped_column(Integer, default=1)


class Medicine(Base):
    """`name` may be a key like '@morning' that clients translate. Today's status is
    derived from MedicineLog (so it resets every day without a cron job)."""

    __tablename__ = "medicines"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    time: Mapped[str] = mapped_column(String(5))  # HH:MM, 24h
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class MedicineLog(Base):
    __tablename__ = "medicine_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"))
    day: Mapped[str] = mapped_column(String(10))  # local YYYY-MM-DD
    taken_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    by: Mapped[str] = mapped_column(String(16), default="patient")  # patient | helper | voice


class Reading(Base):
    __tablename__ = "readings"
    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(8))  # bp | sugar
    value: Mapped[float] = mapped_column(Float)  # systolic, or sugar mg/dL
    value2: Mapped[float | None] = mapped_column(Float, nullable=True)  # diastolic
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    logged_by: Mapped[str] = mapped_column(String(16), default="patient")


class Emergency(Base):
    __tablename__ = "emergencies"
    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(12), default="active")  # active | resolved
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String(16), nullable=True)
    source: Mapped[str] = mapped_column(String(16), default="button")
    phrase: Mapped[str] = mapped_column(String(200), default="")
    trigger_count: Mapped[int] = mapped_column(Integer, default=1)
    caregiver_acked: Mapped[bool] = mapped_column(Boolean, default=False)
    unresponsive: Mapped[bool] = mapped_column(Boolean, default=False)
    awake_pending: Mapped[bool] = mapped_column(Boolean, default=False)
    alert_index: Mapped[int] = mapped_column(Integer, default=0)
    last_alert_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_patient_response_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_awake_prompt_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Database-level dedupe: at most ONE row may have status 'active'.
    __table_args__ = (
        Index("uq_one_active_emergency", "status", unique=True, sqlite_where=text("status = 'active'")),
    )


class AlertLog(Base):
    __tablename__ = "alert_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    emergency_id: Mapped[int] = mapped_column(ForeignKey("emergencies.id"), index=True)
    contact: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(24), default="")
    kind: Mapped[str] = mapped_column(String(16))  # alert | retry | unresponsive
    message: Mapped[str] = mapped_column(String(300), default="")
    simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    delivery: Mapped[str] = mapped_column(String(24), default="not_verified")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
