#!/usr/bin/env python3
"""
Post video to Creazy India - Correct Facebook Reels API approach
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def post_facebook_reel_correct():
    print("=" * 60)
    print("POST FACEBOOK REEL (Correct multiphase upload)")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Sample public video URL
    video_url = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4"
    
    print(f"Video URL: {video_url}")
    print()
    
    # Facebook Reels - Multiphase upload
    print("1. Starting Facebook Reel upload session...")
    try:
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "upload_phase": "start",
            "video_url": video_url,
            "description": "Test Reel from Creazy India! 🎬\n\n#CreazyIndia #TestReel",
        }
        data = await client._request("POST", endpoint, params=params)
        video_id = data.get('video_id')
        upload_url = data.get('upload_url')
        print(f"✅ Upload session started")
        print(f"   Video ID: {video_id}")
        print(f"   Upload URL: {upload_url[:50]}..." if upload_url else "   No upload URL")
    except Exception as e:
        print(f"❌ Start failed: {e}")
        await client.close()
        return
    
    # For video_url approach, we might not need the transfer phase
    # Let's try finish phase
    print("\n2. Finishing upload...")
    try:
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "upload_phase": "finish",
            "video_id": video_id,
        }
        data = await client._request("POST", endpoint, params=params)
        print(f"✅ Upload finished")
        print(f"   Status: {data.get('status')}")
        print(f"   Video ID: {data.get('video_id')}")
    except Exception as e:
        print(f"❌ Finish failed: {e}")
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(post_facebook_reel_correct())