#!/usr/bin/env python3
"""
Test post to Creazy India page - using async properly
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config, PostRequest, Platform, MediaType
from src.api.graph import GraphClient

async def test_post():
    print("=" * 60)
    print("TEST POST TO CREAZY INDIA")
    print("=" * 60)
    
    # Load config from .env
    config = Config()
    print(f"Page ID: {config.page_id}")
    print(f"IG User ID: {config.ig_user_id}")
    print(f"App ID: {config.meta_app_id}")
    print()
    
    # Create Graph client
    client = GraphClient(config)
    
    # Test 1: Get page info
    print("Test 1: Fetching page info...")
    try:
        page_info = await client._request("GET", f"{config.page_id}", params={"fields": "name,id,category"})
        print(f"✅ Page: {page_info.get('name')} ({page_info.get('id')})")
        print(f"   Category: {page_info.get('category')}")
    except Exception as e:
        print(f"❌ Error: {e}")
        await client.close()
        return
    
    # Test 2: Get Instagram account info
    print("\nTest 2: Fetching Instagram account info...")
    try:
        ig_info = await client._request("GET", f"{config.ig_user_id}", params={"fields": "username,id,name,profile_picture_url"})
        print(f"✅ IG: @{ig_info.get('username')} ({ig_info.get('id')})")
        print(f"   Name: {ig_info.get('name')}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test 3: Create a post (text only to Facebook, image required for Instagram)
    print("\nTest 3: Creating test post...")
    print("   This will post to Facebook (text only) and Instagram (needs media)")
    print("   We'll post to Facebook only for this test...")
    print("   Press Ctrl+C to cancel, or wait 3 seconds to continue...")
    await asyncio.sleep(3)
    
    # Facebook only post (text works)
    post = PostRequest(
        text="Hello from Creazy India! 🎉\n\nThis is a test post from the Meta Social Toolkit.\n\n#CreazyIndia #TestPost #MetaAPI",
        platforms=[Platform.FACEBOOK],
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
    print("TEST COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_post())