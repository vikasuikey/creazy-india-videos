#!/usr/bin/env python3
"""
Debug token permissions
"""
import sys
import asyncio
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config
from src.api.graph import GraphClient

async def debug_tokens():
    print("=" * 60)
    print("DEBUG TOKEN PERMISSIONS")
    print("=" * 60)
    
    config = Config()
    
    client = GraphClient(config)
    
    # Debug page access token
    print("\n1. Debugging PAGE ACCESS TOKEN...")
    page_token = config.page_access_token
    app_token = f"{config.meta_app_id}|{config.meta_app_secret}"
    
    debug = await client._request("GET", "debug_token", params={
        "input_token": page_token,
        "access_token": app_token
    })
    data = debug.get("data", {})
    print(f"   Valid: {data.get('is_valid')}")
    print(f"   App ID: {data.get('app_id')}")
    print(f"   Profile ID: {data.get('profile_id')}")
    print(f"   Scopes: {data.get('scopes', [])}")
    if data.get('error'):
        print(f"   Error: {data['error']}")
    
    # Check required scopes
    required = ['pages_read_engagement', 'pages_manage_posts', 'pages_show_list']
    for scope in required:
        has_scope = scope in data.get('scopes', [])
        status = "✅" if has_scope else "❌ MISSING"
        print(f"   {status} {scope}")
    
    # Debug user access token
    print("\n2. Debugging USER ACCESS TOKEN...")
    user_token = config.user_access_token
    debug = await client._request("GET", "debug_token", params={
        "input_token": user_token,
        "access_token": app_token
    })
    data = debug.get("data", {})
    print(f"   Valid: {data.get('is_valid')}")
    print(f"   App ID: {data.get('app_id')}")
    print(f"   User ID: {data.get('user_id')}")
    print(f"   Scopes: {data.get('scopes', [])}")
    if data.get('error'):
        print(f"   Error: {data['error']}")
    
    # Check required scopes
    required_user = ['pages_read_engagement', 'pages_manage_posts', 'pages_show_list', 
                     'instagram_basic', 'instagram_content_publish', 'business_management']
    for scope in required_user:
        has_scope = scope in data.get('scopes', [])
        status = "✅" if has_scope else "❌ MISSING"
        print(f"   {status} {scope}")
    
    # Try to get page info with page token to verify it works
    print("\n3. Testing page access with PAGE TOKEN...")
    try:
        page_info = await client._request("GET", f"{config.page_id}", 
            params={"fields": "name,id,category,access_token"}, 
            token=page_token)
        print(f"   ✅ Page: {page_info.get('name')} ({page_info.get('id')})")
        print(f"   Has page token in response: {'access_token' in page_info}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    await client.close()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(debug_tokens())