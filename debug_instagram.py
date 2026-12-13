#!/usr/bin/env python3
"""
Debug Instagram connection
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def debug_instagram():
    print("=" * 60)
    print("DEBUG INSTAGRAM CONNECTION")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # 1. Check Instagram account details
    print("\n1. Instagram Account Details:")
    try:
        ig_info = await client._request("GET", f"{config.ig_user_id}", 
            params={"fields": "username,id,name,profile_picture_url,media_count,biography"})
        print(f"   Username: @{ig_info.get('username')}")
        print(f"   ID: {ig_info.get('id')}")
        print(f"   Name: {ig_info.get('name')}")
        print(f"   Media Count: {ig_info.get('media_count')}")
        print(f"   Biography: {ig_info.get('biography')}")
        print(f"   Profile Pic: {ig_info.get('profile_picture_url')}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 2. Check if Instagram account is connected to page
    print("\n2. Page Instagram Connection:")
    try:
        page_info = await client._request("GET", f"{config.page_id}", 
            params={"fields": "instagram_business_account{username,id,name}"})
        ig = page_info.get('instagram_business_account')
        if ig:
            print(f"   Connected: @{ig.get('username')} ({ig.get('id')})")
        else:
            print("   ❌ No Instagram account connected to page")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 3. Test media upload to Instagram
    print("\n3. Test Media Upload to Instagram:")
    try:
        # Try to create a media container
        test_image = r"D:\Claude\facebook\meta-social-toolkit\test.jpg"
        
        import mimetypes
        mime_type, _ = mimetypes.guess_type(test_image)
        if not mime_type:
            mime_type = "image/jpeg"
        
        from pathlib import Path
        path = Path(test_image)
        
        files = {"source": (path.name, path.open("rb"), mime_type)}
        params = {"media_type": "IMAGE"}
        
        # Upload to Instagram
        endpoint = f"{config.ig_user_id}/media"
        data = await client._request("POST", endpoint, files=files, params=params)
        print(f"   ✅ Media container created: {data.get('id')}")
        
        # Try to publish
        container_id = data.get('id')
        publish_data = await client._request("POST", f"{config.ig_user_id}/media_publish", 
            json_data={"creation_id": container_id})
        print(f"   ✅ Published: {publish_data.get('id')}")
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(debug_instagram())