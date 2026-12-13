#!/usr/bin/env python3
"""
Post to Creazy India - Check container status before publishing
"""
import sys
import asyncio
import time
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def post_with_status_check():
    print("=" * 60)
    print("POST WITH CONTAINER STATUS CHECK")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Sample public video URL
    video_url = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4"
    
    print(f"Video URL: {video_url}")
    print()
    
    # ============================================================
    # INSTAGRAM REELS - Create container, check status, then publish
    # ============================================================
    print("1. Instagram Reel - Create container...")
    try:
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": "Test Reel from Creazy India! 🎬\n\n#CreazyIndia #TestReel #InstagramReel",
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"   ✅ Container created: {container_id}")
        
        # Check status
        print("   ⏳ Waiting for container to process...")
        for i in range(10):
            await asyncio.sleep(5)
            status_data = await client._request("GET", container_id, params={"fields": "status_code"})
            status = status_data.get('status_code')
            print(f"   Status check {i+1}: {status}")
            if status == "FINISHED":
                print("   ✅ Container ready!")
                break
            elif status in ["ERROR", "EXPIRED"]:
                print(f"   ❌ Container failed: {status}")
                await client.close()
                return
        
        # Publish
        print("   🚀 Publishing...")
        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        ig_id = data.get('id')
        print(f"   ✅ Published: {ig_id}")
        print(f"   🔗 https://instagram.com/p/{ig_id}")
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        ig_id = None
    
    # ============================================================
    # FACEBOOK - Video post with file_url
    # ============================================================
    print("\n2. Facebook Video Post...")
    try:
        endpoint = f"{config.page_id}/videos"
        params = {
            "file_url": video_url,
            "description": "Test Video from Creazy India! 🎬\n\n#CreazyIndia #TestVideo #FacebookVideo",
        }
        data = await client._request("POST", endpoint, params=params)
        fb_id = data.get('id')
        print(f"   ✅ Video posted: {fb_id}")
        print(f"   🔗 https://facebook.com/{fb_id}")
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        fb_id = None
    
    await client.close()
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    if ig_id:
        print(f"✅ Instagram Reel: https://instagram.com/p/{ig_id}")
    if fb_id:
        print(f"✅ Facebook Video: https://facebook.com/{fb_id}")

if __name__ == "__main__":
    asyncio.run(post_with_status_check())