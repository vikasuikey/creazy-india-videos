#!/usr/bin/env python3
"""
Post LOCAL VIDEO FILE using the existing upload_media method
"""
import sys
import asyncio
from pathlib import Path
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config, MediaType
from src.api.graph import GraphClient

async def post_using_upload_media():
    print("=" * 60)
    print("POST USING EXISTING upload_media METHOD")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    video_path = r"D:\Claude\link\Taegan_Hyland\videos\Taegan_Hyland_1938214.mp4"
    
    if not Path(video_path).exists():
        print(f"❌ Video not found: {video_path}")
        await client.close()
        return
    
    print(f"Video: {Path(video_path).name}")
    print(f"Size: {Path(video_path).stat().st_size / 1024 / 1024:.1f} MB")
    print()
    
    # ============================================================
    # FACEBOOK VIDEO - Use existing upload_media method
    # ============================================================
    print("1. Facebook Video (not Reels) - Direct file upload...")
    try:
        # This uses the existing upload_media method which uploads file directly
        media_id = await client.upload_media(video_path, MediaType.VIDEO)
        print(f"   ✅ Video uploaded, media_id: {media_id}")
        
        # Now publish the video
        from src.models.schemas import PostRequest, Platform, PostResponse
        from datetime import datetime
        
        endpoint = f"{config.page_id}/feed"
        data = {
            "message": "Taegan Hyland 💪\n\nAmazing content!\n\n#TaeganHyland #Fitness #Video #CreazyIndia #Viral",
            "attached_media": [{"media_fbid": media_id}]
        }
        
        resp = await client._request("POST", endpoint, json_data=data)
        fb_id = resp.get('id')
        print(f"   ✅ Published: {fb_id}")
        print(f"   🔗 https://facebook.com/{fb_id}")
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        fb_id = None
    
    # ============================================================
    # INSTAGRAM - Need video_url (hosted)
    # ============================================================
    print("\n2. Instagram Reel - Requires hosted video URL")
    print("   Instagram Graph API only supports video_url for Reels")
    print("   You need to upload video to a CDN/S3 first, then use the URL")
    print("   Example hosting: AWS S3, Cloudflare R2, BunnyCDN, etc.")
    
    # Try to see if we can use the regular media endpoint with file upload
    print("\n   Trying direct file upload to Instagram media endpoint...")
    try:
        import mimetypes
        mime_type, _ = mimetypes.guess_type(video_path)
        if not mime_type:
            mime_type = "video/mp4"
        
        # Try different field names
        for field_name in ["source", "video", "file"]:
            try:
                endpoint = f"{config.ig_user_id}/media"
                params = {"media_type": "REELS"}
                
                with open(video_path, "rb") as f:
                    files = {field_name: (Path(video_path).name, f, mime_type)}
                    headers = {"Authorization": f"Bearer {config.page_access_token}"}
                    
                    import httpx
                    async with httpx.AsyncClient(timeout=120.0) as temp_client:
                        resp = await temp_client.post(
                            f"https://graph.facebook.com/v20.0/{endpoint}",
                            params=params,
                            files=files,
                            headers=headers
                        )
                
                print(f"   Field '{field_name}': {resp.status_code} - {resp.text[:200]}")
                if resp.status_code == 200:
                    print(f"   ✅ SUCCESS with '{field_name}' field!")
                    break
            except Exception as e:
                print(f"   Field '{field_name}': Error - {e}")
    except Exception as e:
        print(f"   Error: {e}")
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(post_using_upload_media())