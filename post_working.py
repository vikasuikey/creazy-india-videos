#!/usr/bin/env python3
"""
Post to Creazy India - Working approaches for both platforms
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def post_working_approach():
    print("=" * 60)
    print("POST TO CREAZY INDIA - Working Methods")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Sample public video URL
    video_url = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4"
    
    print(f"Video URL: {video_url}")
    print()
    
    # ============================================================
    # INSTAGRAM REELS - Works with video_url
    # ============================================================
    print("1. Instagram Reel (video_url approach)...")
    try:
        # Create container
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": "Test Reel from Creazy India! 🎬\n\n#CreazyIndia #TestReel #InstagramReel",
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"   ✅ Container created: {container_id}")
        
        # Publish
        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        ig_id = data.get('id')
        print(f"   ✅ Published: {ig_id}")
        print(f"   🔗 https://instagram.com/p/{ig_id}")
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        ig_id = None
    
    # ============================================================
    # FACEBOOK - Regular video post (not Reels)
    # ============================================================
    print("\n2. Facebook Video Post (regular video)...")
    try:
        # Upload video to Facebook
        endpoint = f"{config.page_id}/videos"
        params = {
            "file_url": video_url,  # Facebook uses file_url for videos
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
    
    print("\n📝 NOTES:")
    print("  • Instagram Reels: Works with video_url ✅")
    print("  • Facebook Reels: Requires multiphase upload (complex)")
    print("  • Facebook Video: Works with file_url ✅")
    print("  • For true Facebook Reels: Need to upload video bytes")

if __name__ == "__main__":
    asyncio.run(post_working_approach())