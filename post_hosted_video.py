#!/usr/bin/env python3
"""
Post video to Creazy India using HOSTED VIDEO URL
===================================================
REQUIREMENT: You must host your video first and get a public HTTPS URL

Hosting options:
- Cloudflare R2 (10GB free, S3-compatible)
- AWS S3 (5GB free)
- BunnyCDN (video optimized)
- Your own CDN/server

Once hosted, replace VIDEO_URL below and run this script.
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

# ============================================================
# REPLACE THIS WITH YOUR HOSTED VIDEO URL
# ============================================================
VIDEO_URL = "https://your-cdn.com/Taegan_Hyland_1938214.mp4"
# Example: https://pub-xxxx.r2.dev/Taegan_Hyland_1938214.mp4

async def post_hosted_video():
    print("=" * 60)
    print("POST HOSTED VIDEO TO CREAZY INDIA")
    print("=" * 60)
    
    if "your-cdn.com" in VIDEO_URL:
        print("❌ PLEASE UPDATE VIDEO_URL in this script!")
        print("   Host your video first, then replace:")
        print(f"   VIDEO_URL = \"https://your-actual-cdn.com/video.mp4\"")
        return
    
    config = Config()
    client = GraphClient(config)
    
    caption = "Taegan Hyland 💪\n\nAmazing fitness content!\n\n#TaeganHyland #Fitness #Reels #CreazyIndia #Viral #Workout"
    
    print(f"Video URL: {VIDEO_URL}")
    print(f"Caption: {caption[:50]}...")
    print()
    
    # ============================================================
    # INSTAGRAM REEL (works with video_url)
    # ============================================================
    print("1. Instagram Reel...")
    try:
        # Create container
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": VIDEO_URL,
            "caption": caption,
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"   ✅ Container: {container_id}")
        
        # Check status
        print("   ⏳ Processing...")
        for i in range(20):
            await asyncio.sleep(5)
            status_data = await client._request("GET", container_id, params={"fields": "status_code"})
            status = status_data.get('status_code')
            print(f"   Status: {status}")
            if status == "FINISHED":
                break
            elif status in ["ERROR", "EXPIRED"]:
                print(f"   ❌ Failed: {status}")
                await client.close()
                return
        
        # Publish
        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        ig_id = data.get('id')
        print(f"   ✅ Published: https://instagram.com/p/{ig_id}")
    except Exception as e:
        print(f"   ❌ Instagram failed: {e}")
        ig_id = None
    
    # ============================================================
    # FACEBOOK REEL (multipart upload via video_reels endpoint)
    # ============================================================
    print("\n2. Facebook Reel...")
    try:
        # Start upload session
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "upload_phase": "start",
            "video_url": VIDEO_URL,
        }
        data = await client._request("POST", endpoint, params=params)
        video_id = data.get('video_id')
        print(f"   ✅ Upload started: {video_id}")
        
        # For video_url approach, try finish directly
        params = {
            "upload_phase": "finish",
            "video_id": video_id,
            "description": caption,
        }
        data = await client._request("POST", endpoint, params=params)
        fb_id = data.get('video_id') or data.get('id')
        print(f"   ✅ Published: https://facebook.com/{fb_id}")
    except Exception as e:
        print(f"   ❌ Facebook Reel failed: {e}")
        fb_id = None
        
        # Fallback: Regular Facebook Video post
        print("   🔄 Trying regular Facebook Video...")
        try:
            endpoint = f"{config.page_id}/videos"
            params = {
                "file_url": VIDEO_URL,
                "description": caption,
            }
            data = await client._request("POST", endpoint, params=params)
            fb_id = data.get('id')
            print(f"   ✅ Facebook Video: https://facebook.com/{fb_id}")
        except Exception as e2:
            print(f"   ❌ Facebook Video also failed: {e2}")
            fb_id = None
    
    await client.close()
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    if ig_id:
        print(f"✅ Instagram Reel: https://instagram.com/p/{ig_id}")
    if fb_id:
        print(f"✅ Facebook: https://facebook.com/{fb_id}")
    
    print("\n📝 Next time:")
    print("   1. Host video to CDN")
    print("   2. Update VIDEO_URL in this script")
    print("   3. Run: python post_hosted_video.py")

if __name__ == "__main__":
    asyncio.run(post_hosted_video())