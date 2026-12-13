#!/usr/bin/env python3
"""
Post video to Creazy India using sample video URL
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def post_sample_reels():
    print("=" * 60)
    print("POST SAMPLE REELS (Test with public video)")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Sample public video URL for testing (Big Buck Bunny - creative commons)
    video_url = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4"
    
    print(f"Using test video: {video_url}")
    print()
    
    # Facebook Reel
    print("1. Creating Facebook Reel...")
    try:
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "video_url": video_url,
            "description": "Test Reel from Creazy India! 🎬\n\nSample video via Meta API.\n\n#CreazyIndia #TestReel #MetaAPI",
        }
        data = await client._request("POST", endpoint, params=params)
        fb_id = data.get('id')
        print(f"✅ Facebook Reel created: {fb_id}")
        print(f"   https://facebook.com/{fb_id}")
    except Exception as e:
        print(f"❌ Facebook Reel failed: {e}")
        fb_id = None
    
    # Instagram Reel
    print("\n2. Creating Instagram Reel...")
    try:
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": "Test Reel from Creazy India! 🎬\n\nSample video via Meta API.\n\n#CreazyIndia #TestReel #MetaAPI",
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"✅ Instagram container: {container_id}")
        
        # Publish
        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        ig_id = data.get('id')
        print(f"✅ Instagram Reel published: {ig_id}")
        print(f"   https://instagram.com/p/{ig_id}")
    except Exception as e:
        print(f"❌ Instagram Reel failed: {e}")
        ig_id = None
    
    await client.close()
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    if fb_id:
        print(f"✅ Facebook: https://facebook.com/{fb_id}")
    if ig_id:
        print(f"✅ Instagram: https://instagram.com/p/{ig_id}")

if __name__ == "__main__":
    asyncio.run(post_sample_reels())