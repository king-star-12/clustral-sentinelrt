from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore")
    schema_version: Literal["1.0"]
    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.\-]+$")
    run_id: int = 0
    sequence: int = Field(ge=0)
    timestamp_utc: str
    mono_ms: int = 0
    source: str = Field(min_length=1, max_length=64)


class TelemetryIn(_Base):
    type: Literal["telemetry"] = "telemetry"
    synthetic: bool = True
    # generous *schema* bounds: values outside are corrupt, not merely abnormal
    vibration_mm_s: float = Field(ge=0, le=1000)
    temperature_c: float = Field(ge=-100, le=1000)
    current_a: float = Field(ge=0, le=1000)
    power_w: float = Field(ge=0, le=100000)
    rpm: float = Field(ge=0, le=100000)
    encoder_deviation: float = Field(ge=0, le=1000)
    sensor_valid: bool = True
    application_health: Literal["healthy", "degraded", "fault"] = "healthy"
    missed_deadlines: int = 0
    scenario: str = "unknown"


class EventIn(_Base):
    type: Literal["event"]
    event_kind: str
    sensor: str
    value: float = 0
    limit: float = 0
    detail: str = ""


class InvestigationRequest(BaseModel):
    pass


class ReviewIn(BaseModel):
    state: Literal["pending", "reviewed", "dismissed"]
    note: str = Field(default="", max_length=2000)
