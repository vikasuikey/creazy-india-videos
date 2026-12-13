#!/usr/bin/env python3
"""
Post video to Creazy India - Facebook Reel & Instagram Reel
"""
import sys
import asyncio
from pathlib import Path
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config, PostRequest, Platform, MediaType
from src.api.graph import GraphClient

async def post_video_reels():
    print("=" * 60)
    print("POST VIDEO REELS TO CREAZY INDIA")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Video file
    video_path = r"D:\Claude\link\Taegan_Hyland\videos\Taegan_Hyland_1938214.mp4"
    
    if not Path(video_path).exists():
        print(f"❌ Video not found: {video_path}")
        await client.close()
        return
    
    print(f"Video: {Path(video_path).name}")
    print(f"Size: {Path(video_path).stat().st_size / 1024 / 1024:.1f} MB")
    print()
    
    # Post as Reels to both platforms
    post = PostRequest(
        text="Taegan Hyland 💪\n\nAmazing content!\n\n#TaeganHyland #Fitness #Reels #CreazyIndia #Viral",
        platforms=[Platform.FACEBOOK, Platform.INSTAGRAM],
        media_paths=[video_path],
        media_type=MediaType.VIDEO,
        is_reel=True,  # This makes it a Reel on both platforms
    )
    
    print("Posting as Reels to Facebook & Instagram...")
    print("This may take a while for video upload...")
    print()
    
    try:
        results = await client.publish_post(post)
        for result in results:
            if result.status.value == "published":
                print(f"✅ Post published to {result.platform.value}!")
                print(f"   Post ID: {result.id}")
                print(f"   Permalink: {result.permalink}")
            else:
                print(f"❌ Failed to post to {result.platform.value}: {result.error}")
    except Exception as e:
        print(f"❌ Error publishing: {e}")
        import traceback
        traceback.print_exc()
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(post_video_reels())