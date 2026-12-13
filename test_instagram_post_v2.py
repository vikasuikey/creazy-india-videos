#!/usr/bin/env python3
"""
Test Instagram post with image using correct API approach
"""
import sys
import asyncio
from pathlib import Path
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config, PostRequest, Platform, MediaType
from src.api.graph import GraphClient

async def test_instagram_post_v2():
    print("=" * 60)
    print("TEST INSTAGRAM POST (using image_url approach)")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # For Instagram Graph API, we need a publicly accessible image URL
    # Since we don't have a hosted image, let's use a test URL
    # You can replace this with your own hosted image URL
    test_image_url = "https://picsum.photos/800/800.jpg"  # Test image from picsum
    
    print(f"Using test image URL: {test_image_url}")
    print()
    
    # Test 1: Create media container with image_url
    print("Test 1: Create media container...")
    try:
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "image_url": test_image_url,
            "caption": "Test post from Creazy India! 📸\n\n#CreazyIndia #TestPost #Instagram",
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"✅ Media container created: {container_id}")
    except Exception as e:
        print(f"❌ Error creating container: {e}")
        await client.close()
        return
    
    # Test 2: Publish the container
    print("\nTest 2: Publish media container...")
    try:
        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        post_id = data.get('id')
        print(f"✅ Post published!")
        print(f"   Post ID: {post_id}")
        print(f"   Permalink: https://instagram.com/p/{post_id}")
    except Exception as e:
        print(f"❌ Error publishing: {e}")
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(test_instagram_post_v2())