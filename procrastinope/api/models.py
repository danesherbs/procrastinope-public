"""API data models for Procrastinope."""

from typing import Optional, Literal
from pydantic import BaseModel


class BlockListResponse(BaseModel):
    """Block list response model."""

    name: str
    type: Literal["website"]
    items: list[str]
    enabled: bool


class BlockListCreate(BaseModel):
    """Block list creation model."""

    name: str
    type: Literal["website"]


class ItemAdd(BaseModel):
    """Item addition model."""

    item: str


class ChallengeRequest(BaseModel):
    """Challenge validation request."""

    challenge: str


class ChallengeResponse(BaseModel):
    """Challenge response model."""

    challenge: str


class Settings(BaseModel):
    """Application settings model."""

    challenge_length: int
    auto_restart_enabled: bool
    auto_restart_daemon_running: bool


class SettingsUpdateData(BaseModel):
    """Settings data to update."""

    challenge_length: Optional[int] = None
    auto_restart_enabled: Optional[bool] = None


class SettingsUpdate(BaseModel):
    """Settings update model."""

    settings: SettingsUpdateData
    challenge: Optional[str] = None


class SuggestedBlockList(BaseModel):
    """Suggested block list with description."""

    name: str
    type: Literal["website"]
    items: list[str]
    description: str
