"""Meta Graph API wrapper with retry logic and error handling."""

import json
import mimetypes
from pathlib import Path
from typing import Optional, List, Dict, Any, BinaryIO
from datetime import datetime, timedelta

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.models.schemas import (
    Platform, PostRequest, PostResponse, PostStatus, MediaType,
    Comment, CommentReply, DMConversation, DMMessage, DMReply,
    PageInsights, IGInsights, InsightsMetric, Config
)


GRAPH_BASE = "https://graph.facebook.com"
GRAPH_VERSION = "v20.0"
API_BASE = f"{GRAPH_BASE}/{GRAPH_VERSION}"


class GraphAPIError(Exception):
    def __init__(self, message: str, code: int = 0, subcode: int = 0, fbtrace_id: str = ""):
        super().__init__(message)
        self.code = code
        self.subcode = subcode
        self.fbtrace_id = fbtrace_id


class RateLimitError(GraphAPIError):
    pass


class TokenError(GraphAPIError):
    pass


class GraphClient:
    def __init__(self, config: Config):
        self.config = config
        self.client = httpx.AsyncClient(timeout=60.0)
        self._page_token = config.page_access_token

    async def close(self):
        await self.client.aclose()

    def _headers(self, token: Optional[str] = None) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {token or self._page_token}",
            "Content-Type": "application/json",
        }

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError, RateLimitError)),
    )
    async def _request(
        self,
        method: str,
        endpoint: str,
        token: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = f"{API_BASE}/{endpoint.lstrip('/')}"
        headers = self._headers(token)
        
        if files:
            headers.pop("Content-Type", None)

        resp = await self.client.request(
            method, url, params=params, json=json_data, files=files, headers=headers
        )

        if resp.status_code == 429:
            raise RateLimitError("Rate limited", code=429)

        data = resp.json() if resp.content else {}

        if not resp.is_success:
            error = data.get("error", {})
            msg = error.get("message", f"HTTP {resp.status_code}")
            code = error.get("code", resp.status_code)
            subcode = error.get("error_subcode", 0)
            fbtrace_id = error.get("fbtrace_id", "")
            
            if code in (190, 400) and "token" in msg.lower():
                raise TokenError(msg, code, subcode, fbtrace_id)
            raise GraphAPIError(msg, code, subcode, fbtrace_id)

        return data

    # ============ POSTING ============

    async def upload_media(self, file_path: str, media_type: MediaType, is_reel: bool = False, is_story: bool = False) -> str:
        """Upload media to Facebook/Instagram and return container ID."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Media file not found: {file_path}")

        mime_type, _ = mimetypes.guess_type(str(path))
        if not mime_type:
            mime_type = "application/octet-stream"

        endpoint = f"{self.config.ig_user_id}/media" if is_reel or is_story else f"{self.config.page_id}/photos"
        if media_type == MediaType.VIDEO or is_reel:
            endpoint = f"{self.config.ig_user_id}/media" if is_reel else f"{self.config.page_id}/video_reels" if is_reel else f"{self.config.page_id}/videos"

        files = {"source": (path.name, path.open("rb"), mime_type)}
        
        params = {}
        if is_reel:
            params["media_type"] = "REELS"
        elif is_story:
            params["media_type"] = "STORIES"

        data = await self._request("POST", endpoint, files=files, params=params)
        return data["id"]

    async def publish_post(self, request: PostRequest) -> List[PostResponse]:
        results = []
        
        for platform in request.platforms:
            try:
                if platform == Platform.FACEBOOK:
                    result = await self._publish_facebook(request)
                else:
                    result = await self._publish_instagram(request)
                results.append(result)
            except Exception as e:
                results.append(PostResponse(
                    id="", platform=platform, status=PostStatus.FAILED,
                    created_time=datetime.utcnow(), error=str(e)
                ))
        
        return results

    async def _publish_facebook(self, request: PostRequest) -> PostResponse:
        endpoint = f"{self.config.page_id}/feed"
        data = {"message": request.text}

        if request.media_paths:
            if len(request.media_paths) == 1 and not request.is_reel and not request.is_story:
                media_id = await self.upload_media(request.media_paths[0], request.media_type or MediaType.IMAGE)
                data["attached_media"] = [{"media_fbid": media_id}]
            else:
                # Multi-photo or video
                media_ids = []
                for mp in request.media_paths:
                    mtype = request.media_type or MediaType.IMAGE
                    mid = await self.upload_media(mp, mtype, request.is_reel, request.is_story)
                    media_ids.append(mid)
                data["attached_media"] = [{"media_fbid": mid} for mid in media_ids]

        if request.scheduled_time:
            data["published"] = "false"
            data["scheduled_publish_time"] = int(request.scheduled_time.timestamp())

        resp = await self._request("POST", endpoint, json_data=data)
        
        return PostResponse(
            id=resp.get("id", ""),
            platform=Platform.FACEBOOK,
            status=PostStatus.SCHEDULED if request.scheduled_time else PostStatus.PUBLISHED,
            created_time=datetime.utcnow(),
            permalink=f"https://facebook.com/{resp.get('id', '')}" if resp.get("id") else None,
        )

    async def _publish_instagram(self, request: PostRequest) -> PostResponse:
        if not request.media_paths:
            raise ValueError("Instagram requires at least one media file")

        # Create media container
        media_ids = []
        for mp in request.media_paths:
            mtype = request.media_type or MediaType.IMAGE
            mid = await self.upload_media(mp, mtype, request.is_reel, request.is_story)
            media_ids.append(mid)

        # Publish
        if len(media_ids) == 1 and not request.is_reel and not request.is_story:
            endpoint = f"{self.config.ig_user_id}/media_publish"
            data = {"creation_id": media_ids[0]}
        else:
            # Carousel
            endpoint = f"{self.config.ig_user_id}/media"
            data = {
                "media_type": "CAROUSEL",
                "children": media_ids,
                "caption": request.text,
            }
            if request.is_reel:
                data["media_type"] = "REELS"

            container = await self._request("POST", endpoint, json_data=data)
            container_id = container["id"]
            
            # Publish carousel
            publish_resp = await self._request("POST", f"{self.config.ig_user_id}/media_publish", json_data={"creation_id": container_id})
            return PostResponse(
                id=publish_resp.get("id", ""),
                platform=Platform.INSTAGRAM,
                status=PostStatus.SCHEDULED if request.scheduled_time else PostStatus.PUBLISHED,
                created_time=datetime.utcnow(),
                permalink=f"https://instagram.com/p/{publish_resp.get('id', '')}" if publish_resp.get("id") else None,
            )

        if request.scheduled_time:
            data["scheduled_publish_time"] = int(request.scheduled_time.timestamp())

        resp = await self._request("POST", endpoint, json_data=data)
        
        return PostResponse(
            id=resp.get("id", ""),
            platform=Platform.INSTAGRAM,
            status=PostStatus.SCHEDULED if request.scheduled_time else PostStatus.PUBLISHED,
            created_time=datetime.utcnow(),
            permalink=f"https://instagram.com/p/{resp.get('id', '')}" if resp.get("id") else None,
        )

    # ============ COMMENTS ============

    async def get_comments(self, post_id: str, platform: Platform, since: Optional[datetime] = None, limit: int = 100) -> List[Comment]:
        params = {"fields": "id,message,from,created_time,like_count", "limit": limit}
        if since:
            params["since"] = since.strftime("%Y-%m-%d")

        if platform == Platform.FACEBOOK:
            endpoint = f"{post_id}/comments"
            data = await self._request("GET", endpoint, params=params)
            return [
                Comment(
                    id=c["id"],
                    post_id=post_id,
                    platform=Platform.FACEBOOK,
                    from_name=c["from"]["name"],
                    from_id=c["from"]["id"],
                    message=c["message"],
                    created_time=datetime.fromisoformat(c["created_time"].replace("Z", "+00:00")),
                    like_count=c.get("like_count", 0),
                )
                for c in data.get("data", [])
            ]
        else:
            endpoint = f"{post_id}/comments"
            data = await self._request("GET", endpoint, params=params)
            return [
                Comment(
                    id=c["id"],
                    post_id=post_id,
                    platform=Platform.INSTAGRAM,
                    from_name=c["from"]["username"],
                    from_id=c["from"]["id"],
                    message=c["text"],
                    created_time=datetime.fromisoformat(c["timestamp"].replace("Z", "+00:00")),
                    like_count=c.get("like_count", 0),
                )
                for c in data.get("data", [])
            ]

    async def reply_to_comment(self, reply: CommentReply) -> Dict[str, Any]:
        if reply.platform == Platform.FACEBOOK:
            endpoint = f"{reply.comment_id}/comments"
        else:
            endpoint = f"{reply.comment_id}/replies"
        
        return await self._request("POST", endpoint, json_data={"message": reply.message})

    # ============ DMs ============

    async def get_conversations(self, platform: Platform, limit: int = 50) -> List[DMConversation]:
        if platform == Platform.FACEBOOK:
            endpoint = f"{self.config.page_id}/conversations"
            params = {"fields": "id,participants,updated_time,unread_count", "limit": limit}
            data = await self._request("GET", endpoint, params=params)
            return [
                DMConversation(
                    id=c["id"],
                    platform=Platform.FACEBOOK,
                    participants=[p["name"] for p in c.get("participants", {}).get("data", [])],
                    updated_time=datetime.fromisoformat(c["updated_time"].replace("Z", "+00:00")),
                    unread_count=c.get("unread_count", 0),
                )
                for c in data.get("data", [])
            ]
        else:
            # Instagram uses Messenger API for DMs
            endpoint = f"{self.config.ig_user_id}/conversations"
            params = {"fields": "id,participants,updated_time", "limit": limit}
            data = await self._request("GET", endpoint, params=params)
            return [
                DMConversation(
                    id=c["id"],
                    platform=Platform.INSTAGRAM,
                    participants=[p["username"] for p in c.get("participants", {}).get("data", [])],
                    updated_time=datetime.fromisoformat(c["updated_time"].replace("Z", "+00:00")),
                )
                for c in data.get("data", [])
            ]

    async def get_messages(self, conversation_id: str, platform: Platform, limit: int = 50) -> List[DMMessage]:
        if platform == Platform.FACEBOOK:
            endpoint = f"{conversation_id}/messages"
            params = {"fields": "id,from,message,created_time,attachments", "limit": limit}
            data = await self._request("GET", endpoint, params=params)
            return [
                DMMessage(
                    id=m["id"],
                    conversation_id=conversation_id,
                    platform=Platform.FACEBOOK,
                    from_id=m["from"]["id"],
                    from_name=m["from"]["name"],
                    message=m.get("message", ""),
                    created_time=datetime.fromisoformat(m["created_time"].replace("Z", "+00:00")),
                    attachments=m.get("attachments", {}).get("data", []),
                )
                for m in data.get("data", [])
            ]
        else:
            endpoint = f"{conversation_id}/messages"
            params = {"fields": "id,from,message,created_time,attachments", "limit": limit}
            data = await self._request("GET", endpoint, params=params)
            return [
                DMMessage(
                    id=m["id"],
                    conversation_id=conversation_id,
                    platform=Platform.INSTAGRAM,
                    from_id=m["from"]["id"],
                    from_name=m["from"]["username"],
                    message=m.get("message", ""),
                    created_time=datetime.fromisoformat(m["created_time"].replace("Z", "+00:00")),
                    attachments=m.get("attachments", {}).get("data", []),
                )
                for m in data.get("data", [])
            ]

    async def send_dm(self, reply: DMReply) -> Dict[str, Any]:
        endpoint = f"{reply.conversation_id}/messages"
        return await self._request("POST", endpoint, json_data={"message": reply.message})

    # ============ ANALYTICS ============

    async def get_page_insights(
        self,
        metrics: List[str],
        since: datetime,
        until: datetime,
        period: str = "day"
    ) -> PageInsights:
        params = {
            "metric": ",".join(metrics),
            "period": period,
            "since": int(since.timestamp()),
            "until": int(until.timestamp()),
        }
        endpoint = f"{self.config.page_id}/insights"
        data = await self._request("GET", endpoint, params=params)
        
        insights = []
        for m in data.get("data", []):
            insights.append(InsightsMetric(
                name=m["name"],
                period=m["period"],
                values=m["values"],
                title=m.get("title", m["name"]),
                description=m.get("description", ""),
            ))
        
        return PageInsights(
            page_id=self.config.page_id,
            period_start=since,
            period_end=until,
            metrics=insights,
        )

    async def get_ig_insights(
        self,
        metrics: List[str],
        since: datetime,
        until: datetime,
        period: str = "day"
    ) -> IGInsights:
        params = {
            "metric": ",".join(metrics),
            "period": period,
            "since": int(since.timestamp()),
            "until": int(until.timestamp()),
        }
        endpoint = f"{self.config.ig_user_id}/insights"
        data = await self._request("GET", endpoint, params=params)
        
        insights = []
        for m in data.get("data", []):
            insights.append(InsightsMetric(
                name=m["name"],
                period=m["period"],
                values=m["values"],
                title=m.get("title", m["name"]),
                description=m.get("description", ""),
            ))
        
        return IGInsights(
            ig_user_id=self.config.ig_user_id,
            period_start=since,
            period_end=until,
            metrics=insights,
        )

    # ============ TOKEN MANAGEMENT ============

    async def refresh_page_token(self) -> str:
        """Exchange user token for long-lived page token."""
        if not self.config.user_access_token or not self.config.meta_app_id or not self.config.meta_app_secret:
            raise ValueError("Missing credentials for token refresh")
        
        # First, get long-lived user token
        params = {
            "grant_type": "fb_exchange_token",
            "client_id": self.config.meta_app_id,
            "client_secret": self.config.meta_app_secret,
            "fb_exchange_token": self.config.user_access_token,
        }
        data = await self._request("GET", "oauth/access_token", params=params)
        long_lived_user_token = data["access_token"]

        # Then get page token
        params = {"fields": "access_token", "access_token": long_lived_user_token}
        data = await self._request("GET", f"{self.config.page_id}", params=params)
        
        self._page_token = data["access_token"]
        return self._page_token

    async def debug_token(self, token: Optional[str] = None) -> Dict[str, Any]:
        params = {"input_token": token or self._page_token}
        if self.config.meta_app_id and self.config.meta_app_secret:
            params["access_token"] = f"{self.config.meta_app_id}|{self.config.meta_app_secret}"
        return await self._request("GET", "debug_token", params=params)