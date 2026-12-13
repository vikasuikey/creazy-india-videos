#!/usr/bin/env python3
"""
Post LOCAL VIDEO FILE to Creazy India using direct file upload
"""
import sys
import asyncio
from pathlib import Path
sys.path.insert(0, r"D:\Claude\facebook\Creazy India")

from src.models.schemas import Config, MediaType
from src.api.graph import GraphClient

async def post_local_video():
    print("=" * 60)
    print("POST LOCAL VIDEO FILE TO CREAZY INDIA")
    print("=" * 60)
    
    config = Config()
    client = GraphClient(config)
    
    # Local video file
    video_path = r"D:\Claude\link\Taegan_Hyland\videos\Taegan_Hyland_1938214.mp4"
    
    if not Path(video_path).exists():
        print(f"❌ Video not found: {video_path}")
        await client.close()
        return
    
    print(f"Video: {Path(video_path).name}")
    print(f"Size: {Path(video_path).stat().st_size / 1024 / 1024:.1f} MB")
    print()
    
    # ============================================================
    # INSTAGRAM REEL - Upload local video file directly
    # ============================================================
    print("1. Instagram Reel - Upload local video file...")
    try:
        import mimetypes
        mime_type, _ = mimetypes.guess_type(video_path)
        if not mime_type:
            mime_type = "video/mp4"
        
        # Upload to Instagram
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
        }
        
        with open(video_path, "rb") as f:
            files = {"video": (Path(video_path).name, f, mime_type)}
            # Remove content-type header for multipart
            headers = {"Authorization": f"Bearer {config.page_access_token}"}
            
            import httpx
            async with httpx.AsyncClient(timeout=120.0) as temp_client:
                resp = await temp_client.post(
                    f"https://graph.facebook.com/v20.0/{endpoint}",
                    params=params,
                    files=files,
                    headers=headers
                )
        
        if resp.status_code == 200:
            data = resp.json()
            container_id = data.get('id')
            print(f"   ✅ Container created: {container_id}")
            
            # Check status
            print("   ⏳ Waiting for container to process...")
            for i in range(20):
                await asyncio.sleep(5)
                status_data = await client._request("GET", container_id, params={"fields": "status_code"})
                status = status_data.get('status_code')
                print(f"   Status check {i+1}: {status}")
                if status == "FINISHED":
                    print("   ✅ Container ready!")
                    break
                elif status in ["ERROR", "EXPIRED"]:
                    print(f"   ❌ Container failed: {status}")
                    # Try to get error details
                    err_data = await client._request("GET", container_id, params={"fields": "status_code,error_message"})
                    print(f"   Error: {err_data.get('error_message')}")
                    await client.close()
                    return
            
            # Publish
            print("   🚀 Publishing...")
            endpoint = f"{config.ig_user_id}/media_publish"
            data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
            ig_id = data.get('id')
            print(f"   ✅ Published: {ig_id}")
            print(f"   🔗 https://instagram.com/p/{ig_id}")
        else:
            print(f"   ❌ Upload failed: {resp.status_code} - {resp.text}")
            ig_id = None
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        ig_id = None
    
    # ============================================================
    # FACEBOOK REEL - Upload local video file directly
    # ============================================================
    print("\n2. Facebook Reel - Upload local video file...")
    try:
        import mimetypes
        mime_type, _ = mimetypes.guess_type(video_path)
        if not mime_type:
            mime_type = "video/mp4"
        
        # Facebook Reels multiphase upload
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "upload_phase": "start",
        }
        
        with open(video_path, "rb") as f:
            files = {"video": (Path(video_path).name, f, mime_type)}
            headers = {"Authorization": f"Bearer {config.page_access_token}"}
            
            import httpx
            async with httpx.AsyncClient(timeout=120.0) as temp_client:
                resp = await temp_client.post(
                    f"https://graph.facebook.com/v20.0/{endpoint}",
                    params=params,
                    files=files,
                    headers=headers
                )
        
        if resp.status_code == 200:
            data = resp.json()
            video_id = data.get('video_id')
            upload_url = data.get('upload_url')
            print(f"   ✅ Upload session started")
            print(f"   Video ID: {video_id}")
            
            # Upload video bytes to upload_url
            if upload_url:
                with open(video_path, "rb") as f:
                    headers = {"Authorization": f"Bearer {config.page_access_token}"}
                    async with httpx.AsyncClient(timeout=120.0) as temp_client:
                        resp = await temp_client.post(
                            upload_url,
                            content=f.read(),
                            headers={"Authorization": f"Bearer {config.page_access_token}", "Content-Type": mime_type}
                        )
                
                print(f"   Upload response: {resp.status_code}")
            
            # Finish upload
            params = {
                "upload_phase": "finish",
                "video_id": video_id,
                "description": "Taegan Hyland 💪\n\nAmazing content!\n\n#TaeganHyland #Fitness #Reels #CreazyIndia #Viral",
            }
            async with httpx.AsyncClient(timeout=60.0) as temp_client:
                resp = await temp_client.post(
                    f"https://graph.facebook.com/v20.0/{config.page_id}/video_reels",
                    params=params,
                    headers={"Authorization": f"Bearer {config.page_access_token}", "Content-Type": "application/json"}
                )
            
            if resp.status_code == 200:
                data = resp.json()
                fb_id = data.get('video_id') or data.get('id')
                print(f"   ✅ Facebook Reel published: {fb_id}")
                print(f"   🔗 https://facebook.com/{fb_id}")
            else:
                print(f"   ❌ Finish failed: {resp.status_code} - {resp.text}")
                fb_id = None
        else:
            print(f"   ❌ Start failed: {resp.status_code} - {resp.text}")
            fb_id = None
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        fb_id = None
    
    await client.close()
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    if ig_id:
        print(f"✅ Instagram Reel: https://instagram.com/p/{ig_id}")
    if fb_id:
        print(f"✅ Facebook Reel: https://facebook.com/{fb_id}")

if __name__ == "__main__":
    asyncio.run(post_local_video())