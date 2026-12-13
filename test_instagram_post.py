#!/usr/bin/env python3
"""
Test Instagram post with image to Creazy India
"""
import sys
import asyncio
from pathlib import Path
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config, PostRequest, Platform, MediaType
from src.api.graph import GraphClient

async def test_instagram_post():
    print("=" * 60)
    print("TEST INSTAGRAM POST WITH IMAGE")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Check for test image
    test_images = [
        r"D:\Claude\facebook\meta-social-toolkit\test.jpg",
        r"D:\Claude\facebook\Creazy India\test.jpg",
    ]
    
    image_path = None
    for img in test_images:
        if Path(img).exists():
            image_path = img
            break
    
    if not image_path:
        print("❌ No test image found. Please provide an image path.")
        print("   You can add an image to: D:\\Claude\\facebook\\Creazy India\\test.jpg")
        await client.close()
        return
    
    print(f"Using image: {image_path}")
    print()
    
    # Instagram post (requires media)
    print("Posting to Instagram with image...")
    
    post = PostRequest(
        text="Hello Instagram from Creazy India! 📸\n\nTest post with image via Meta API.\n\n#CreazyIndia #Instagram #TestPost",
        platforms=[Platform.INSTAGRAM],
        media_paths=[image_path],
        media_type=MediaType.IMAGE,
    )
    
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
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(test_instagram_post())