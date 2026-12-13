"""Pydantic models for Meta Graph API responses and toolkit config."""

from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Platform(str, Enum):
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"


class PostStatus(str, Enum):
    PUBLISHED = "published"
    SCHEDULED = "scheduled"
    DRAFT = "draft"
    FAILED = "failed"


class MediaType(str, Enum):
    IMAGE = "IMAGE"
    VIDEO = "VIDEO"
    CAROUSEL = "CAROUSEL"
    REEL = "REEL"
    STORY = "STORY"


class PostRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    platforms: List[Platform] = Field(default=[Platform.FACEBOOK, Platform.INSTAGRAM])
    media_paths: List[str] = Field(default_factory=list)
    media_type: Optional[MediaType] = None
    scheduled_time: Optional[datetime] = None
    is_reel: bool = False
    is_story: bool = False


class PostResponse(BaseModel):
    id: str
    platform: Platform
    status: PostStatus
    created_time: datetime
    permalink: Optional[str] = None
    error: Optional[str] = None


class Comment(BaseModel):
    id: str
    post_id: str
    platform: Platform
    from_name: str
    from_id: str
    message: str
    created_time: datetime
    like_count: int = 0
    replied: bool = False


class CommentReply(BaseModel):
    comment_id: str
    platform: Platform
    message: str


class DMConversation(BaseModel):
    id: str
    platform: Platform
    participants: List[str]
    updated_time: datetime
    unread_count: int = 0


class DMMessage(BaseModel):
    id: str
    conversation_id: str
    platform: Platform
    from_id: str
    from_name: str
    message: str
    created_time: datetime
    attachments: List[Dict[str, Any]] = Field(default_factory=list)


class DMReply(BaseModel):
    conversation_id: str
    platform: Platform
    message: str


class InsightsMetric(BaseModel):
    name: str
    period: str
    values: List[Dict[str, Any]]
    title: str
    description: str


class PageInsights(BaseModel):
    page_id: str
    period_start: datetime
    period_end: datetime
    metrics: List[InsightsMetric]
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


class IGInsights(BaseModel):
    ig_user_id: str
    period_start: datetime
    period_end: datetime
    metrics: List[InsightsMetric]
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


class ScheduledJob(BaseModel):
    id: str
    post_request: PostRequest
    next_run: datetime
    recurrence: Optional[str] = None  # cron expression
    enabled: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Config(BaseSettings):
    page_access_token: str
    page_id: str
    ig_user_id: str
    meta_app_id: Optional[str] = None
    meta_app_secret: Optional[str] = None
    user_access_token: Optional[str] = None
    google_service_account_json: Optional[str] = None
    google_sheet_id: Optional[str] = None
    timezone: str = "UTC"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )