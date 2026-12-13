#!/usr/bin/env python3
"""
Post video to Creazy India using video_url approach (for Reels)
Note: Facebook/Instagram Reels API requires publicly accessible video URL
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def post_video_reels_url():
    print("=" * 60)
    print("POST VIDEO REELS TO CREAZY INDIA (URL approach)")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # For Reels, we need a publicly accessible video URL
    # You need to host the video somewhere accessible (CDN, S3, etc.)
    # For testing, we'll show the process - replace with your hosted URL
    video_url = "https://your-cdn.com/path/to/Taegan_Hyland_1938214.mp4"
    
    print("⚠️  IMPORTANT: Reels API requires publicly accessible video URL")
    print(f"   Replace this with your hosted video URL:")
    print(f"   {video_url}")
    print()
    
    if "your-cdn.com" in video_url:
        print("❌ Please update the video_url with your actual hosted video URL")
        print("   You can upload to: AWS S3, Cloudflare R2, BunnyCDN, etc.")
        await client.close()
        return
    
    # Facebook Reel
    print("1. Creating Facebook Reel...")
    try:
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "video_url": video_url,
            "description": "Taegan Hyland 💪\n\nAmazing content!\n\n#TaeganHyland #Fitness #Reels #CreazyIndia #Viral",
        }
        data = await client._request("POST", endpoint, params=params)
        fb_id = data.get('id')
        print(f"✅ Facebook Reel created: {fb_id}")
    except Exception as e:
        print(f"❌ Facebook Reel failed: {e}")
        fb_id = None
    
    # Instagram Reel
    print("\n2. Creating Instagram Reel...")
    try:
        # Step 1: Create media container
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": "Taegan Hyland 💪\n\nAmazing content!\n\n#TaeganHyland #Fitness #Reels #CreazyIndia #Viral",
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"✅ Instagram container created: {container_id}")
        
        # Step 2: Publish
        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        ig_id = data.get('id')
        print(f"✅ Instagram Reel published: {ig_id}")
        print(f"   Permalink: https://instagram.com/p/{ig_id}")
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
    asyncio.run(post_video_reels_url())