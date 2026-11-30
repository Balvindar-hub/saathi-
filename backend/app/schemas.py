import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    phone: str = Field(default="", max_length=24)


class OnboardIn(BaseModel):
    language: str = "hi"
    name: str = Field(default="", max_length=80)
    contacts: list[ContactIn] = Field(default_factory=list, max_length=5)


class PairIn(BaseModel):
    code: str = Field(min_length=1, max_length=8)


class VoiceIn(BaseModel):
    text: str = Field(max_length=300)
    language: str = "hi"


class TakeIn(BaseModel):
    medicine_id: int | None = None
    by: Literal["patient", "helper", "voice"] = "patient"


class MedicineIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    time: str

    @field_validator("time")
    @classmethod
    def _hhmm(cls, v: str) -> str:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v):
            raise ValueError("time must be HH:MM (24h)")
        return v


class ReadingIn(BaseModel):
    type: Literal["bp", "sugar"]
    value: float
    value2: float | None = None
    logged_by: Literal["patient", "helper", "voice"] = "patient"

    @model_validator(mode="after")
    def _ranges(self):
        if self.type == "bp":
            if self.value2 is None:
                raise ValueError("BP needs two numbers (upper and lower)")
            if not (70 <= self.value <= 250 and 40 <= self.value2 <= 150 and self.value > self.value2):
                raise ValueError("BP numbers look wrong; upper must be higher than lower")
        else:
            self.value2 = None
            if not (30 <= self.value <= 600):
                raise ValueError("sugar value looks wrong")
        return self


class EmergencyStartIn(BaseModel):
    source: Literal["button", "voice", "helper"] = "button"
    phrase: str | None = Field(default=None, max_length=200)


class AckIn(BaseModel):
    by: Literal["patient", "caregiver"]
    emergency_id: int | None = None


class ResolveIn(BaseModel):
    by: Literal["patient", "caregiver", "helper"]
    emergency_id: int | None = None
