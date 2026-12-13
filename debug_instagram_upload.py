#!/usr/bin/env python3
"""
Debug Instagram video upload - check correct API
"""
import sys
import asyncio
from pathlib import Path
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def debug_instagram_upload():
    print("=" * 60)
    print("DEBUG INSTAGRAM VIDEO UPLOAD")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Try different approaches
    video_path = r"D:\Claude\link\Taegan_Hyland\videos\Taegan_Hyland_1938214.mp4"
    
    import mimetypes
    mime_type, _ = mimetypes.guess_type(video_path)
    if not mime_type:
        mime_type = "video/mp4"
    
    # Approach 1: Try with 'source' field instead of 'video'
    print("1. Try with 'source' field...")
    try:
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
        }
        
        with open(video_path, "rb") as f:
            files = {"source": (Path(video_path).name, f, mime_type)}
            headers = {"Authorization": f"Bearer {config.page_access_token}"}
            
            import httpx
            async with httpx.AsyncClient(timeout=120.0) as temp_client:
                resp = await temp_client.post(
                    f"https://graph.facebook.com/v20.0/{endpoint}",
                    params=params,
                    files=files,
                    headers=headers
                )
        
        print(f"   Status: {resp.status_code}")
        print(f"   Response: {resp.text[:500]}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Approach 2: Try Instagram regular video (not Reels) first
    print("\n2. Try Instagram regular video (not Reels)...")
    try:
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "VIDEO",
        }
        
        with open(video_path, "rb") as f:
            files = {"source": (Path(video_path).name, f, mime_type)}
            headers = {"Authorization": f"Bearer {config.page_access_token}"}
            
            import httpx
            async with httpx.AsyncClient(timeout=120.0) as temp_client:
                resp = await temp_client.post(
                    f"https://graph.facebook.com/v20.0/{endpoint}",
                    params=params,
                    files=files,
                    headers=headers
                )
        
        print(f"   Status: {resp.status_code}")
        print(f"   Response: {resp.text[:500]}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Approach 3: Check what fields are supported
    print("\n3. Check Instagram API docs via Graph Explorer...")
    print("   Go to: https://developers.facebook.com/tools/explorer/")
    print("   Select App: 2406630480151845")
    print("   GET /{ig_user_id}?fields=media{media_type,media_url,permalink}")
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(debug_instagram_upload())