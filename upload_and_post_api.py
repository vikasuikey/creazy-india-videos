#!/usr/bin/env python3
"""
Complete workflow: Upload videos to GitHub via API + Post to Creazy India
NO GIT CLI REQUIRED - Uses GitHub REST API directly
"""
import os
import sys
import asyncio
import base64
import requests
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================
GITHUB_USERNAME = "vikasuikey"
REPO_NAME = "creazy-india-videos"
VIDEO_SOURCE_DIR = r"D:\Claude\link\Taegan_Hyland\videos"

# Post settings
CAPTION_TEMPLATE = """{filename}

Amazing content! 💪

#CreazyIndia #Fitness #Reels #Viral #Workout"""

GITHUB_API = "https://api.github.com"

def get_headers():
    token = os.getenv('GITHUB_TOKEN')
    if not token:
        raise Exception("GITHUB_TOKEN not set!")
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

def repo_exists():
    """Check if repo exists"""
    url = f"{GITHUB_API}/repos/{GITHUB_USERNAME}/{REPO_NAME}"
    resp = requests.get(url, headers=get_headers())
    return resp.status_code == 200

def create_repo():
    """Create new repository"""
    url = f"{GITHUB_API}/user/repos"
    data = {
        "name": REPO_NAME,
        "description": "Videos for Creazy India posts",
        "private": False,
        "auto_init": True
    }
    resp = requests.post(url, headers=get_headers(), json=data)
    if resp.status_code not in (201, 200):
        raise Exception(f"Failed to create repo: {resp.text}")
    print(f"✅ Created repo: {GITHUB_USERNAME}/{REPO_NAME}")
    return resp.json()

def get_file_sha(path):
    """Get SHA of existing file"""
    url = f"{GITHUB_API}/repos/{GITHUB_USERNAME}/{REPO_NAME}/contents/{path}"
    resp = requests.get(url, headers=get_headers())
    if resp.status_code == 200:
        return resp.json().get('sha')
    return None

def upload_file(local_path, repo_path):
    """Upload file to GitHub via API"""
    url = f"{GITHUB_API}/repos/{GITHUB_USERNAME}/{REPO_NAME}/contents/{repo_path}"
    
    # Read and encode file
    content = Path(local_path).read_bytes()
    encoded = base64.b64encode(content).decode('utf-8')
    
    sha = get_file_sha(repo_path)
    
    data = {
        "message": f"Add {Path(local_path).name}",
        "content": encoded,
        "branch": "main",
    }
    if sha:
        data["sha"] = sha
    
    resp = requests.put(url, headers=get_headers(), json=data)
    if resp.status_code not in (201, 200):
        raise Exception(f"Failed to upload {repo_path}: {resp.text}")
    
    print(f"   ✅ Uploaded: {repo_path}")
    return True

def upload_all_videos():
    """Upload all videos from source directory"""
    video_files = list(Path(VIDEO_SOURCE_DIR).glob("*.mp4"))
    if not video_files:
        raise Exception(f"No .mp4 files found in {VIDEO_SOURCE_DIR}")
    
    print(f"📤 Uploading {len(video_files)} videos to GitHub...")
    for video in video_files:
        upload_file(video, video.name)
    
    print("✅ All videos uploaded!")
    return video_files

def generate_jsdelivr_urls(video_files):
    """Generate jsDelivr URLs"""
    urls = {}
    for video in video_files:
        urls[video.name] = f"https://cdn.jsdelivr.net/gh/{GITHUB_USERNAME}/{REPO_NAME}/{video.name}"
    return urls

async def post_to_creazy_india(video_urls):
    """Post videos to Creazy India Facebook & Instagram"""
    sys.path.insert(0, r"D:\Claude\facebook\Creazy India")
    
    from src.models.schemas import Config
    from src.api.graph import GraphClient
    
    config = Config()
    client = GraphClient(config)
    
    results = {}
    
    for filename, video_url in video_urls.items():
        print(f"\n{'='*60}")
        print(f"POSTING: {filename}")
        print(f"{'='*60}")
        print(f"URL: {video_url}")
        
        caption = CAPTION_TEMPLATE.format(filename=filename.replace('.mp4', '').replace('_', ' '))
        
        # Instagram Reel
        print("1. Instagram Reel...")
        ig_id = None
        try:
            endpoint = f"{config.ig_user_id}/media"
            params = {"media_type": "REELS", "video_url": video_url, "caption": caption}
            data = await client._request("POST", endpoint, params=params)
            container_id = data.get('id')
            print(f"   Container: {container_id}")
            
            # Wait for processing
            for i in range(30):
                await asyncio.sleep(5)
                status_data = await client._request("GET", container_id, params={"fields": "status_code"})
                status = status_data.get('status_code')
                print(f"   Status: {status}")
                if status == "FINISHED":
                    break
                elif status in ["ERROR", "EXPIRED"]:
                    raise Exception(f"Container failed: {status}")
            
            endpoint = f"{config.ig_user_id}/media_publish"
            data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
            ig_id = data.get('id')
            print(f"   ✅ Published: https://instagram.com/p/{ig_id}")
        except Exception as e:
            print(f"   ❌ Instagram failed: {e}")
        
        # Facebook Reel
        print("2. Facebook Reel...")
        fb_id = None
        try:
            endpoint = f"{config.page_id}/video_reels"
            params = {"upload_phase": "start", "video_url": video_url}
            data = await client._request("POST", endpoint, params=params)
            video_id = data.get('video_id')
            print(f"   Upload started: {video_id}")
            
            params = {"upload_phase": "finish", "video_id": video_id, "description": caption}
            data = await client._request("POST", endpoint, params=params)
            fb_id = data.get('video_id') or data.get('id')
            print(f"   ✅ Published: https://facebook.com/{fb_id}")
        except Exception as e:
            print(f"   ❌ Facebook Reel failed: {e}")
            # Fallback: Regular video
            try:
                print("   🔄 Trying regular Facebook Video...")
                endpoint = f"{config.page_id}/videos"
                params = {"file_url": video_url, "description": caption}
                data = await client._request("POST", endpoint, params=params)
                fb_id = data.get('id')
                print(f"   ✅ Published: https://facebook.com/{fb_id}")
            except Exception as e2:
                print(f"   ❌ Facebook Video also failed: {e2}")
        
        results[filename] = {"instagram": ig_id, "facebook": fb_id, "url": video_url}
    
    await client.close()
    return results

def print_summary(results):
    print(f"\n{'='*60}")
    print("FINAL SUMMARY")
    print(f"{'='*60}")
    
    for filename, result in results.items():
        print(f"\n📹 {filename}")
        print(f"   URL: {result['url']}")
        if result['instagram']:
            print(f"   ✅ Instagram: https://instagram.com/p/{result['instagram']}")
        else:
            print(f"   ❌ Instagram: Failed")
        if result['facebook']:
            print(f"   ✅ Facebook: https://facebook.com/{result['facebook']}")
        else:
            print(f"   ❌ Facebook: Failed")

async def main():
    print("="*60)
    print("UPLOAD TO GITHUB (API) + POST TO CREAZY INDIA")
    print("="*60)
    
    # Check token
    if not os.getenv('GITHUB_TOKEN'):
        print("❌ GITHUB_TOKEN not set!")
        return
    
    # Step 1: Ensure repo exists
    print("\n📦 STEP 1: Check/Create GitHub repo")
    if repo_exists():
        print(f"✅ Repo exists: {GITHUB_USERNAME}/{REPO_NAME}")
    else:
        create_repo()
    
    # Step 2: Upload videos
    print("\n📤 STEP 2: Upload videos via GitHub API")
    video_files = upload_all_videos()
    
    # Step 3: Generate URLs
    print("\n🔗 STEP 3: Generate jsDelivr URLs")
    video_urls = generate_jsdelivr_urls(video_files)
    for name, url in video_urls.items():
        print(f"   {name}: {url}")
    
    print("\n⏳ Waiting 15 seconds for CDN propagation...")
    await asyncio.sleep(15)
    
    # Step 4: Post to Creazy India
    print("\n📱 STEP 4: Post to Creazy India (FB + Instagram)")
    results = await post_to_creazy_india(video_urls)
    
    # Summary
    print_summary(results)
    print(f"\n{'='*60}")
    print("DONE!")
    print(f"{'='*60}")

if __name__ == "__main__":
    asyncio.run(main())