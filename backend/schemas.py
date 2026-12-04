import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, AwareDatetime, field_validator

Classification = Literal["AUTHORIZED", "UNAUTHORIZED", "SUSPICIOUS", "ABNORMAL"]
Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
IncidentStatus = Literal["OPEN", "INVESTIGATING", "RESOLVED"]
Category = Literal["UNAUTHORIZED_DEVICE", "MAC_MISMATCH", "ABNORMAL_COMMUNICATION"]


class Identity(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    mac_address: str
    ip_address: IPvAnyAddress

    @field_validator("mac_address")
    @classmethod
    def normalize_mac(cls, value):
        value = value.replace("-", ":").upper()
        if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", value):
            raise ValueError("Enter a six-octet MAC address, e.g. AA:BB:CC:DD:EE:FF")
        return value


class DeviceRegistration(Identity):
    device_name: str = Field(min_length=1, max_length=80, pattern=r"^[^<>\x00-\x1f]+$")
    replaces_device_id: str | None = Field(default=None, min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class Heartbeat(Identity):
    timestamp: AwareDatetime
    communication_mode: Literal["NORMAL", "BURST"] = "NORMAL"
    source: Literal["DEVICE", "CONTROLLED_TEST"] = "DEVICE"


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: IncidentStatus


class CommandCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command: Literal["NORMAL", "BURST", "STATUS"]


class CommandAck(Heartbeat):
    command_id: int = Field(ge=1)
    status: Literal["EXECUTED", "FAILED"] = "EXECUTED"
    error: str | None = Field(default=None, max_length=160)


class SimulationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    device_name: str = Field(min_length=1, max_length=80, pattern=r"^[^<>\x00-\x1f]+$")
    simulator_type: Literal["MOBILE", "LAPTOP", "UNKNOWN"] = "UNKNOWN"


class SimulationMode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["NORMAL", "BURST"] = "NORMAL"


class BrowserClientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    device_name: str = Field(min_length=1, max_length=80, pattern=r"^[^<>\x00-\x1f]+$")


class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=10, max_length=2500)
    recommendations: list[str] = Field(min_length=1, max_length=6)

    @field_validator("recommendations")
    @classmethod
    def bounded_actions(cls, values):
        if any(not value.strip() or len(value) > 500 for value in values):
            raise ValueError("Recommendation length is invalid")
        return values

